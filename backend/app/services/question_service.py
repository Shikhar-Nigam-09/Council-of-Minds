"""
services/question_service.py
------------------------------
Async service layer for the POST /api/v1/questions/ask endpoint.

Responsibilities
----------------
1. Dispatch the full Council chain via asyncio.to_thread (keeps event loop free).
2. Persist all artefacts to the database:
   - questions table
   - agent_outputs table (5 rows)
   - final_answers table
   - confidence_scores table
3. Map internal models to the AskQuestionResponse API schema.
"""

import asyncio
import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List

from sqlalchemy.ext.asyncio import AsyncSession

from app.chains.council_chain import CouncilResult, run_council_chain
from app.models.question import Question, AgentOutput as AgentOutputORM
from app.models.answer import FinalAnswer, ConfidenceScore
from app.schemas.question import (
    AskQuestionResponse,
    FinalAnswerResponse,
    ConfidenceResponse,
    AgentOutputResponse,
    ChallengerResponse,
    SourceResponse,
)

logger = logging.getLogger("council_of_minds.services.question")


async def ask_question(
    db: AsyncSession,
    user_id: str,
    question_text: str,
    weights: Dict[str, int],
) -> AskQuestionResponse:
    """
    Execute the complete Council of Minds pipeline and persist results.

    Parameters
    ----------
    db            : Async database session (injected by FastAPI).
    user_id       : UUID of the authenticated user.
    question_text : The user's question string.
    weights       : Agent weight dict summing to 100.

    Returns
    -------
    AskQuestionResponse matching the Phase 2 architecture schema.
    """
    from app.core.utils import sanitize_html
    
    # 0. Sanitize input
    question_text = sanitize_html(question_text)
    
    logger.info("QuestionService: Processing question for user %s ...", user_id)

    # ── 1. Run the council chain natively via asyncio ────────────────────────
    # The entire chain is now fully asynchronous down to the LangChain primitives!
    result: CouncilResult = await run_council_chain(user_id, question_text, weights)
    logger.info("QuestionService: Council chain completed in %d ms.", result.processing_ms)

    from app.repositories.question_repository import QuestionRepository, FinalAnswerRepository
    from app.repositories.agent_output_repository import AgentOutputRepository
    from app.repositories.confidence_score_repository import ConfidenceScoreRepository

    # ── 2. Persist: Question ─────────────────────────────────────────────
    question_repo = QuestionRepository(db)
    question_row = Question(
        user_id=user_id,
        question_text=question_text,
        weights_json=json.dumps(weights),
        processing_ms=result.processing_ms,
    )
    question_row = await question_repo.create(question_row)
    logger.info("QuestionService: Saved question row id=%s", question_row.id)

    # ── 3. Persist: AgentOutputs (5 rows) ────────────────────────────────
    ao_repo = AgentOutputRepository(db)
    for ao in result.agent_outputs:
        agent_row = AgentOutputORM(
            question_id=question_row.id,
            agent_name=ao.agent_name,
            perspective_text=ao.perspective,
            key_points_json=json.dumps(ao.key_points),
            self_confidence=ao.confidence,
            agreement_signal=ao.agreement_signal,
        )
        db.add(agent_row) # batching adds
    await db.flush()
    logger.info("QuestionService: Saved 5 agent_output rows.")

    # ── 4. Persist: FinalAnswer ──────────────────────────────────────────
    answer_repo = FinalAnswerRepository(db)
    final_row = FinalAnswer(
        question_id=question_row.id,
        answer_text=result.aggregator_output.final_answer,
        dominant_perspective=result.aggregator_output.dominant_perspective,
        weights_applied_json=json.dumps(weights),
    )
    final_row = await answer_repo.create(final_row)
    logger.info("QuestionService: Saved final_answer row id=%s", final_row.id)

    # ── 5. Persist: ConfidenceScore ──────────────────────────────────────
    conf_repo = ConfidenceScoreRepository(db)
    conf = result.confidence
    confidence_row = ConfidenceScore(
        question_id=question_row.id,
        final_answer_id=final_row.id,
        overall_score=conf.score,
        retrieval_quality=conf.retrieval_quality,
        agent_agreement=conf.agent_agreement_score,
        evidence_count=conf.evidence_count,
        evidence_count_score=conf.evidence_count_score,
        risk_level=conf.risk_level,
        challenger_json=conf.challenger_json,
    )
    confidence_row = await conf_repo.create(confidence_row)
    logger.info("QuestionService: Saved confidence_score row (score=%d).", conf.score)

    # ── 6. Commit everything ─────────────────────────────────────────────
    await db.commit()
    logger.info("QuestionService: All rows committed successfully.")

    # ── 7. Build API response ────────────────────────────────────────────
    response = AskQuestionResponse(
        question_id=question_row.id,
        question=question_text,
        final_answer=FinalAnswerResponse(
            text=result.aggregator_output.final_answer,
            dominant_perspective=result.aggregator_output.dominant_perspective,
        ),
        confidence=ConfidenceResponse(
            score=conf.score,
            label=conf.label,
            retrieval_quality=conf.retrieval_quality,
            agent_agreement_score=conf.agent_agreement_score,
            evidence_count=conf.evidence_count,
        ),
        agent_outputs=[
            AgentOutputResponse(
                agent_name=ao.agent_name,
                perspective=ao.perspective,
                key_points=ao.key_points,
                agreement_signal=ao.agreement_signal,
                self_confidence=ao.confidence,
            )
            for ao in result.agent_outputs
        ],
        challenger=ChallengerResponse(
            assumptions=result.challenger_output.assumptions,
            missing_info=result.challenger_output.missing_info,
            alternative_views=result.challenger_output.alternative_views,
            risk_level=result.challenger_output.risk_level,
            challenger_note=result.challenger_output.challenger_note,
        ),
        sources=[
            SourceResponse(
                document_name=r.get("metadata", {}).get("filename", "unknown"),
                chunk_text=r.get("content", ""),
                relevance_score=r.get("score", 0.0),
            )
            for r in result.retrieval_results
        ],
        weights_used=weights,
        processing_ms=result.processing_ms,
        created_at=question_row.created_at,
    )

    logger.info("QuestionService: Response built. question_id=%s, score=%d",
                response.question_id, conf.score)
    return response
