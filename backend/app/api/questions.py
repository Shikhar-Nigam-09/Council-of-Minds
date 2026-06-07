"""
api/questions.py
-----------------
API router for the Council of Minds question pipeline.

Endpoints
---------
POST /api/v1/questions/ask   — Execute the full reasoning pipeline.

Requires JWT authentication. Returns the exact AskQuestionResponse
schema defined in Phase 2.
"""

import logging
import asyncio
from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.api.auth import get_current_user
from app.models.user import User
from app.schemas.question import AskQuestionRequest, AskQuestionResponse
from app.services import question_service

logger = logging.getLogger("council_of_minds.api.questions")

router = APIRouter()


@router.post(
    "/ask",
    response_model=AskQuestionResponse,
    status_code=status.HTTP_200_OK,
    summary="Ask the Council of Minds",
    description=(
        "Submit a question to the multi-agent reasoning pipeline. "
        "All 5 agents run in parallel, the Aggregator synthesises a final answer "
        "weighted by the provided agent weights, the Challenger audits the answer, "
        "and a confidence score is computed. Results are persisted to the database."
    ),
)
async def ask_question(
    request: AskQuestionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AskQuestionResponse:
    """
    Execute the complete Council of Minds pipeline.

    The pipeline executes the following steps:
    1. Retrieve relevant document context from the user's FAISS index.
    2. Run 5 specialist agents in parallel (Logical, Rational, Practical,
       Spiritual, Skeptical).
    3. Aggregate agent perspectives into a unified final answer, weighted by
       the user's custom agent weights.
    4. Challenger audits the final answer for assumptions, gaps, and risks.
    5. Compute a confidence score (0-100) from retrieval quality, agent
       agreement, and evidence count.
    6. Persist all results to the database.

    **Authentication**: Bearer token required.
    """
    logger.info(
        "POST /questions/ask: user=%s, question_len=%d",
        current_user.id,
        len(request.question),
    )

    try:
        response = await question_service.ask_question(
            db=db,
            user_id=current_user.id,
            question_text=request.question,
            weights=request.weights,
        )
    except asyncio.TimeoutError:
        logger.error("API: Request timed out due to LLM provider delay.")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The AI is currently overloaded and could not process your request in time. Please try again later."
        )
    except Exception as e:
        logger.error(f"API Error asking question: {e}", exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

    logger.info(
        "POST /questions/ask: completed. question_id=%s, score=%d, processing_ms=%d",
        response.question_id,
        response.confidence.score,
        response.processing_ms,
    )
    return response
