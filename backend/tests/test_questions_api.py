"""
tests/test_questions_api.py
---------------------------
Unit tests for the Phase 9 Question Pipeline orchestration.

Tests the POST /api/v1/questions/ask endpoint, ensuring it:
1. Validates inputs.
2. Calls the question service which persists everything to the DB.
3. Maps outputs to the exact AskQuestionResponse schema.

All LLM chain executions are mocked to run without API credits.
"""

import sys
import os
import json
import pytest
from httpx import ASGITransport, AsyncClient
from unittest.mock import patch, AsyncMock

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app.main import app
from app.core.database import get_db, Base, engine, AsyncSessionLocal
from app.core.security import create_access_token
from app.models.user import User
from app.chains.council_chain import CouncilResult
from app.agents.base import AgentOutput
from app.agents.aggregator_agent import AggregatorOutput
from app.agents.challenger_agent import ChallengerOutput
from app.services.confidence_service import ConfidenceResult


@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"


@pytest.fixture(autouse=True)
async def setup_test_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def test_user():
    async with AsyncSessionLocal() as session:
        user = User(email="test_questions@example.com", display_name="Test Questions User")
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user


@pytest.fixture
def auth_headers(test_user):
    token = create_access_token(data={"sub": test_user.id})
    return {"Authorization": f"Bearer {token}"}


def _mock_council_result():
    agents = [
        AgentOutput(
            agent_name=n,
            perspective=f"Perspective of {n} agent.",
            key_points=[f"{n} point 1", f"{n} point 2"],
            confidence=0.8,
            agreement_signal="agree",
        )
        for n in ["logical", "rational", "practical", "spiritual", "skeptical"]
    ]
    
    aggregator = AggregatorOutput(
        final_answer="This is the synthesized final answer that satisfies the 50 character minimum length requirement.",
        dominant_perspective="logical",
        synthesis_notes="Synthesized well.",
    )
    
    challenger = ChallengerOutput(
        assumptions=["Assumption A"],
        missing_info=["Missing Info B"],
        alternative_views=["Alt View C"],
        risk_level="low",
        challenger_note="Looks good.",
    )
    
    confidence = ConfidenceResult(
        score=85,
        label="High",
        retrieval_quality=0.9,
        agent_agreement_score=0.8,
        evidence_count=4,
        evidence_count_score=0.5,
        risk_level="low",
        challenger_json=challenger.model_dump_json(),
    )
    
    return CouncilResult(
        agent_outputs=agents,
        aggregator_output=aggregator,
        challenger_output=challenger,
        confidence=confidence,
        retrieval_results=[{"content": "chunk 1", "score": 0.9, "metadata": {"filename": "doc.pdf"}}],
        processing_ms=1500,
    )


@pytest.mark.anyio
async def test_ask_question_endpoint(auth_headers, test_user):
    # Mock the actual chain execution
    with patch("app.services.question_service.run_council_chain") as mock_chain:
        mock_chain.return_value = _mock_council_result()
        
        request_payload = {
            "question": "What is the meaning of life?",
            "weights": {
                "logical": 20,
                "rational": 20,
                "practical": 20,
                "spiritual": 20,
                "skeptical": 20
            }
        }
        
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post(
                "/api/v1/questions/ask",
                json=request_payload,
                headers=auth_headers
            )
            
        assert response.status_code == 200
        data = response.json()
        
        # Verify AskQuestionResponse schema structure
        assert "question_id" in data
        assert data["question"] == "What is the meaning of life?"
        
        assert "final_answer" in data
        assert data["final_answer"]["text"] == "This is the synthesized final answer that satisfies the 50 character minimum length requirement."
        assert data["final_answer"]["dominant_perspective"] == "logical"
        
        assert "confidence" in data
        assert data["confidence"]["score"] == 85
        assert data["confidence"]["label"] == "High"
        assert data["confidence"]["evidence_count"] == 4
        
        assert "agent_outputs" in data
        assert len(data["agent_outputs"]) == 5
        assert data["agent_outputs"][0]["agent_name"] == "logical"
        
        assert "challenger" in data
        assert data["challenger"]["risk_level"] == "low"
        
        assert "sources" in data
        assert len(data["sources"]) == 1
        assert data["sources"][0]["document_name"] == "doc.pdf"
        
        assert data["processing_ms"] == 1500
        assert data["weights_used"]["logical"] == 20


@pytest.mark.anyio
async def test_ask_question_validation_error(auth_headers):
    # Invalid weights sum
    request_payload = {
        "question": "Test?",
        "weights": {
            "logical": 10,
            "rational": 10,
            "practical": 10,
            "spiritual": 10,
            "skeptical": 10
        }
    }
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.post(
            "/api/v1/questions/ask",
            json=request_payload,
            headers=auth_headers
        )
        assert response.status_code == 422
