"""
chains/council_chain.py
------------------------
Complete Council of Minds orchestration chain.

Executes the full pipeline synchronously (designed to be called via
asyncio.to_thread from the async question service):

    Question + User_ID
        ↓
    Retriever (FAISS cosine similarity)
        ↓
    RunnableParallel → 5 Agents
        ↓
    Aggregator (llama-3.3-70b-versatile)
        ↓
    Challenger (llama-3.3-70b-versatile)
        ↓
    Confidence Engine (0.4R + 0.4A + 0.2E)
        ↓
    CouncilResult (all outputs bundled)

No database I/O here — that is handled by question_service.py.
"""

import logging
import time
from typing import Any, Dict, List, Optional
from pydantic import BaseModel

from app.agents.base import AgentOutput as AgentOutputSchema
from app.agents.runner import run_all_agents_parallel
from app.agents.aggregator_agent import AggregatorOutput, run_aggregator
from app.agents.challenger_agent import ChallengerOutput, run_challenger
from app.chains.retrieval_chain import UserFAISSRetrievalChain
from app.services.confidence_service import ConfidenceResult, compute_confidence

logger = logging.getLogger("council_of_minds.chains.council")


# ---------------------------------------------------------------------------
# Result bundle
# ---------------------------------------------------------------------------

class CouncilResult(BaseModel):
    """
    Immutable result bundle returned by run_council_chain.

    Contains every artefact produced by the pipeline so the question service
    can persist them to the database and map them to API response schemas.
    """
    agent_outputs: List[AgentOutputSchema]
    aggregator_output: AggregatorOutput
    challenger_output: ChallengerOutput
    confidence: ConfidenceResult
    retrieval_results: List[Dict[str, Any]]
    processing_ms: int


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------

async def run_council_chain(
    user_id: str,
    question: str,
    weights: Dict[str, int],
) -> CouncilResult:
    """
    Execute the complete Council of Minds reasoning pipeline with caching.
    """
    import json
    from app.core.cache import cache
    
    t0 = time.perf_counter()
    
    # TIER 3 CACHE: Check if we have the exact answer for this user, question, and weights
    weights_hash = json.dumps(weights, sort_keys=True)
    ans_cache_key = f"ans:{user_id}:{question}:{weights_hash}"
    
    cached_result = cache.get(ans_cache_key)
    if cached_result is not None:
        logger.info("CouncilChain: CACHE HIT for complete council chain. Bypassing all LLM agents.")
        
        # We need to adjust processing_ms slightly to show it was instantaneous
        cached_result.processing_ms = int((time.perf_counter() - t0) * 1000)
        return cached_result

    # ── Step 1: Retrieve context ─────────────────────────────────────────
    logger.info("CouncilChain [1/5]: Retrieving context for user %s ...", user_id)
    chain = UserFAISSRetrievalChain(user_id=user_id)
    if chain.has_index():
        retrieval_results = await chain.search(question, limit=4)
    else:
        logger.warning("CouncilChain: User %s has no FAISS index. Proceeding with empty context.", user_id)
        retrieval_results = []

    context = "\n\n---\n\n".join(
        r.get("content", "") for r in retrieval_results
    ) if retrieval_results else ""

    logger.info("CouncilChain [1/5]: Retrieved %d chunk(s).", len(retrieval_results))

    # ── Step 2: Run 5 agents in parallel ─────────────────────────────────
    logger.info("CouncilChain [2/5]: Running 5 agents in parallel ...")
    agent_outputs = await run_all_agents_parallel(context, question)
    logger.info("CouncilChain [2/5]: All 5 agents completed.")

    # ── Step 3: Aggregator ───────────────────────────────────────────────
    logger.info("CouncilChain [3/5]: Running Aggregator ...")
    aggregator_output = await run_aggregator(context, question, agent_outputs, weights)
    logger.info("CouncilChain [3/5]: Aggregator completed. dominant=%s",
                aggregator_output.dominant_perspective)

    # ── Step 4: Challenger ───────────────────────────────────────────────
    logger.info("CouncilChain [4/5]: Running Challenger ...")
    try:
        challenger_output = await run_challenger(
            context, question,
            aggregator_output.final_answer,
            aggregator_output.dominant_perspective,
            agent_outputs,
        )
        logger.info("CouncilChain [4/5]: Challenger completed. risk=%s",
                    challenger_output.risk_level)
    except Exception as e:
        logger.error(f"CouncilChain [4/5]: Challenger failed catastrophically ({e}). Injecting fallback.")
        challenger_output = ChallengerOutput(
            assumptions=["Could not audit assumptions due to LLM failure."],
            missing_info=["Could not audit missing info due to LLM failure."],
            alternative_views=["Could not audit alternative views due to LLM failure."],
            risk_level="high",
            challenger_note="The Challenger Agent was completely unavailable. Proceed with caution."
        )

    # ── Step 5: Confidence scoring ───────────────────────────────────────
    logger.info("CouncilChain [5/5]: Computing confidence score ...")
    confidence = compute_confidence(retrieval_results, agent_outputs, challenger_output)
    logger.info("CouncilChain [5/5]: Confidence = %d (%s)", confidence.score, confidence.label)

    processing_ms = int((time.perf_counter() - t0) * 1000)
    logger.info("CouncilChain: Pipeline completed in %d ms.", processing_ms)

    result = CouncilResult(
        agent_outputs=agent_outputs,
        aggregator_output=aggregator_output,
        challenger_output=challenger_output,
        confidence=confidence,
        retrieval_results=retrieval_results,
        processing_ms=processing_ms,
    )
    
    # Save to Tier 3 cache
    cache.set(ans_cache_key, result)
    
    return result
