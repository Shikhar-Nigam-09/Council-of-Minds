"""
services/confidence_service.py
-------------------------------
Confidence scoring engine for the Council of Minds pipeline.

Computes an overall confidence score (0-100) from three weighted subscores:

    confidence = 0.4 × retrieval_quality
               + 0.4 × agent_agreement
               + 0.2 × evidence_score

Each subscore is normalised to [0.0, 1.0] before weighting.

Inputs
------
- Retrieval results  : list of dicts with a ``score`` key (cosine similarity).
- Agent outputs      : list of 5 AgentOutput instances (confidence + agreement_signal).
- Challenger output  : ChallengerOutput with risk_level (stored but does NOT
                       affect the numerical confidence score — it is surfaced
                       separately in the API response).

Outputs
-------
- ``ConfidenceResult`` : Pydantic model matching the ``ConfidenceResponse``
  schema from Phase 2, plus extra fields for ORM persistence.

No existing files, schemas, or tables are modified.
"""

import json
import logging
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.agents.base import AgentOutput
from app.agents.challenger_agent import ChallengerOutput

logger = logging.getLogger("council_of_minds.services.confidence")


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

WEIGHT_RETRIEVAL = 0.4
WEIGHT_AGREEMENT = 0.4
WEIGHT_EVIDENCE  = 0.2

# Evidence count scaling: at this many chunks the evidence subscore saturates
# to 1.0.  Below this, the subscore is linearly proportional.
EVIDENCE_SATURATION = 8


# ---------------------------------------------------------------------------
# Result model (internal)
# ---------------------------------------------------------------------------

class ConfidenceResult(BaseModel):
    """
    Full confidence breakdown.

    Maps to ConfidenceResponse (schemas/question.py):
        score               -> ConfidenceResponse.score           (int 0-100)
        label               -> ConfidenceResponse.label           (str)
        retrieval_quality   -> ConfidenceResponse.retrieval_quality (float 0-1)
        agent_agreement_score -> ConfidenceResponse.agent_agreement_score (float 0-1)
        evidence_count      -> ConfidenceResponse.evidence_count  (int)

    Extra fields for ORM persistence (ConfidenceScore table):
        evidence_count_score -> normalised evidence subscore (float 0-1)
        risk_level           -> from ChallengerOutput ("low"|"medium"|"high")
        challenger_json      -> full ChallengerOutput serialised as JSON
    """

    score: int = Field(..., ge=0, le=100, description="Overall confidence 0-100.")
    label: str = Field(..., description="Human-readable confidence label.")
    retrieval_quality: float = Field(..., ge=0.0, le=1.0)
    agent_agreement_score: float = Field(..., ge=0.0, le=1.0)
    evidence_count: int = Field(..., ge=0)
    evidence_count_score: float = Field(..., ge=0.0, le=1.0)
    risk_level: Optional[str] = Field(None, description="low | medium | high")
    challenger_json: Optional[str] = Field(None, description="Serialised ChallengerOutput.")


# ---------------------------------------------------------------------------
# Subscore calculators
# ---------------------------------------------------------------------------

def _compute_retrieval_quality(retrieval_results: List[Dict[str, Any]]) -> float:
    """
    Average cosine similarity across all retrieved chunks.

    Returns 0.0 when no results are available (user has no documents).
    Scores are already in [0.0, 1.0] thanks to L2-normalisation in Phase 5.
    """
    if not retrieval_results:
        return 0.0

    scores = [r.get("score", 0.0) for r in retrieval_results]
    avg = sum(scores) / len(scores)

    # Clamp to [0, 1] defensively
    return max(0.0, min(1.0, avg))


def _compute_agent_agreement(agent_outputs: List[AgentOutput]) -> float:
    """
    Compute an agreement score from the 5 agents' agreement signals
    and self-confidence values.

    Scoring rules:
    - agreement_signal:  agree → 1.0,  partial → 0.5,  disagree → 0.0
    - Each agent's contribution = signal_score × agent_confidence

    The final agreement score is the mean of the 5 weighted contributions,
    normalised to [0.0, 1.0].
    """
    signal_map = {"agree": 1.0, "partial": 0.5, "disagree": 0.0}

    if not agent_outputs:
        return 0.0

    weighted_signals = []
    for ao in agent_outputs:
        signal_value = signal_map.get(ao.agreement_signal, 0.5)
        # Weight by agent's self-confidence so that a low-confidence "agree"
        # contributes less than a high-confidence "agree".
        weighted_signals.append(signal_value * ao.confidence)

    # Max possible per agent is 1.0 × 1.0 = 1.0, so mean stays in [0, 1].
    return sum(weighted_signals) / len(weighted_signals)


def _compute_evidence_score(evidence_count: int) -> float:
    """
    Linear ramp from 0 to 1 as evidence_count goes from 0 to EVIDENCE_SATURATION.
    Saturates at 1.0 beyond that threshold.
    """
    if evidence_count <= 0:
        return 0.0
    return min(1.0, evidence_count / EVIDENCE_SATURATION)


def _score_to_label(score: int) -> str:
    """Map an integer confidence score to a human-readable label."""
    if score >= 80:
        return "High"
    elif score >= 50:
        return "Medium"
    elif score >= 25:
        return "Low"
    else:
        return "Very Low"


# ---------------------------------------------------------------------------
# Public interface
# ---------------------------------------------------------------------------

def compute_confidence(
    retrieval_results: List[Dict[str, Any]],
    agent_outputs: List[AgentOutput],
    challenger_output: Optional[ChallengerOutput] = None,
) -> ConfidenceResult:
    """
    Compute the overall confidence score for a Council of Minds response.

    Parameters
    ----------
    retrieval_results : list[dict]
        Results from RetrievalService.retrieve_context().
        Each dict must have a ``score`` key (cosine similarity float).
    agent_outputs : list[AgentOutput]
        The 5 reasoning agent outputs from run_all_agents_parallel().
    challenger_output : ChallengerOutput | None
        Output from the Challenger agent.  The ``risk_level`` is stored
        alongside the confidence score but does NOT affect the numerical
        value — it is surfaced separately so the user can interpret it.

    Returns
    -------
    ConfidenceResult
        Contains the integer score (0-100), label, all subscores, and the
        serialised challenger data for ORM persistence.
    """
    logger.info("ConfidenceService: computing confidence score...")

    # 1. Retrieval quality subscore
    retrieval_quality = _compute_retrieval_quality(retrieval_results)
    logger.debug("  retrieval_quality = %.4f", retrieval_quality)

    # 2. Agent agreement subscore
    agent_agreement_score = _compute_agent_agreement(agent_outputs)
    logger.debug("  agent_agreement_score = %.4f", agent_agreement_score)

    # 3. Evidence count subscore
    evidence_count = len(retrieval_results)
    evidence_count_score = _compute_evidence_score(evidence_count)
    logger.debug("  evidence_count = %d, evidence_count_score = %.4f",
                 evidence_count, evidence_count_score)

    # 4. Weighted sum → 0.0-1.0 → scale to 0-100
    raw = (
        WEIGHT_RETRIEVAL * retrieval_quality
        + WEIGHT_AGREEMENT * agent_agreement_score
        + WEIGHT_EVIDENCE  * evidence_count_score
    )
    overall_score = int(round(raw * 100))
    overall_score = max(0, min(100, overall_score))
    label = _score_to_label(overall_score)

    # 5. Challenger metadata (stored but not scored)
    risk_level = challenger_output.risk_level if challenger_output else None
    challenger_json = (
        challenger_output.model_dump_json() if challenger_output else None
    )

    result = ConfidenceResult(
        score=overall_score,
        label=label,
        retrieval_quality=retrieval_quality,
        agent_agreement_score=agent_agreement_score,
        evidence_count=evidence_count,
        evidence_count_score=evidence_count_score,
        risk_level=risk_level,
        challenger_json=challenger_json,
    )

    logger.info(
        "ConfidenceService: score=%d (%s), retrieval=%.2f, agreement=%.2f, "
        "evidence=%d (%.2f), risk=%s",
        result.score, result.label,
        result.retrieval_quality, result.agent_agreement_score,
        result.evidence_count, result.evidence_count_score,
        result.risk_level,
    )

    return result
