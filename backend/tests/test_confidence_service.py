"""
tests/test_confidence_service.py
---------------------------------
Unit tests for Phase 8: Confidence Engine.

No external API calls or database access required — all inputs are
constructed in-memory.

Tests verify:
  - ConfidenceResult schema validation
  - Retrieval quality subscore calculation
  - Agent agreement subscore calculation
  - Evidence count subscore calculation (linear ramp + saturation)
  - Overall weighted formula: 0.4 retrieval + 0.4 agreement + 0.2 evidence
  - Score-to-label mapping boundaries
  - Edge cases: empty retrieval, zero-confidence agents, no challenger
  - Full integration with ChallengerOutput
"""

import sys
import os
import json
import unittest

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app.agents.base import AgentOutput
from app.agents.challenger_agent import ChallengerOutput
from app.services.confidence_service import (
    ConfidenceResult,
    compute_confidence,
    _compute_retrieval_quality,
    _compute_agent_agreement,
    _compute_evidence_score,
    _score_to_label,
    WEIGHT_RETRIEVAL,
    WEIGHT_AGREEMENT,
    WEIGHT_EVIDENCE,
    EVIDENCE_SATURATION,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_agent_output(name, confidence=0.75, signal="agree"):
    return AgentOutput(
        agent_name=name,
        perspective=(
            f"The {name} agent's perspective with sufficient length "
            "for schema validation and testing purposes."
        ),
        key_points=[f"{name} point 1", f"{name} point 2"],
        confidence=confidence,
        agreement_signal=signal,
    )


def _default_agents(confidence=0.75, signal="agree"):
    return [
        _make_agent_output(n, confidence, signal)
        for n in ("logical", "rational", "practical", "spiritual", "skeptical")
    ]


def _make_retrieval_results(scores):
    return [{"content": f"chunk {i}", "score": s, "metadata": {}}
            for i, s in enumerate(scores)]


def _make_challenger(risk="medium"):
    return ChallengerOutput(
        assumptions=["Assumption 1", "Assumption 2"],
        missing_info=["Missing item 1"],
        alternative_views=["Alt view 1"],
        risk_level=risk,
        challenger_note="This is a test challenger note for validation purposes.",
    )


# ---------------------------------------------------------------------------
# 1. Retrieval quality subscore
# ---------------------------------------------------------------------------

class TestRetrievalQuality(unittest.TestCase):

    def test_perfect_scores(self):
        results = _make_retrieval_results([1.0, 1.0, 1.0, 1.0])
        self.assertAlmostEqual(_compute_retrieval_quality(results), 1.0)

    def test_zero_scores(self):
        results = _make_retrieval_results([0.0, 0.0, 0.0])
        self.assertAlmostEqual(_compute_retrieval_quality(results), 0.0)

    def test_mixed_scores(self):
        results = _make_retrieval_results([0.9, 0.7, 0.5, 0.3])
        expected = (0.9 + 0.7 + 0.5 + 0.3) / 4  # 0.6
        self.assertAlmostEqual(_compute_retrieval_quality(results), expected, places=4)

    def test_empty_results(self):
        self.assertAlmostEqual(_compute_retrieval_quality([]), 0.0)

    def test_single_result(self):
        results = _make_retrieval_results([0.82])
        self.assertAlmostEqual(_compute_retrieval_quality(results), 0.82, places=4)

    def test_clamps_above_one(self):
        # Defensive: in case a buggy retrieval pipeline returns > 1.0
        results = [{"content": "x", "score": 1.5, "metadata": {}}]
        self.assertAlmostEqual(_compute_retrieval_quality(results), 1.0)


# ---------------------------------------------------------------------------
# 2. Agent agreement subscore
# ---------------------------------------------------------------------------

class TestAgentAgreement(unittest.TestCase):

    def test_all_agree_full_confidence(self):
        agents = _default_agents(confidence=1.0, signal="agree")
        # Each contributes 1.0 * 1.0 = 1.0, mean = 1.0
        self.assertAlmostEqual(_compute_agent_agreement(agents), 1.0)

    def test_all_disagree_full_confidence(self):
        agents = _default_agents(confidence=1.0, signal="disagree")
        # Each contributes 0.0 * 1.0 = 0.0, mean = 0.0
        self.assertAlmostEqual(_compute_agent_agreement(agents), 0.0)

    def test_all_partial_full_confidence(self):
        agents = _default_agents(confidence=1.0, signal="partial")
        # Each contributes 0.5 * 1.0 = 0.5, mean = 0.5
        self.assertAlmostEqual(_compute_agent_agreement(agents), 0.5)

    def test_all_agree_half_confidence(self):
        agents = _default_agents(confidence=0.5, signal="agree")
        # Each contributes 1.0 * 0.5 = 0.5, mean = 0.5
        self.assertAlmostEqual(_compute_agent_agreement(agents), 0.5)

    def test_mixed_signals(self):
        agents = [
            _make_agent_output("logical", confidence=0.9, signal="agree"),
            _make_agent_output("rational", confidence=0.8, signal="agree"),
            _make_agent_output("practical", confidence=0.7, signal="partial"),
            _make_agent_output("spiritual", confidence=0.6, signal="partial"),
            _make_agent_output("skeptical", confidence=1.0, signal="disagree"),
        ]
        # logical: 1.0 * 0.9 = 0.9
        # rational: 1.0 * 0.8 = 0.8
        # practical: 0.5 * 0.7 = 0.35
        # spiritual: 0.5 * 0.6 = 0.3
        # skeptical: 0.0 * 1.0 = 0.0
        expected = (0.9 + 0.8 + 0.35 + 0.3 + 0.0) / 5
        self.assertAlmostEqual(_compute_agent_agreement(agents), expected, places=4)

    def test_zero_confidence_agents(self):
        agents = _default_agents(confidence=0.0, signal="agree")
        # 1.0 * 0.0 = 0.0 for each
        self.assertAlmostEqual(_compute_agent_agreement(agents), 0.0)

    def test_empty_agents(self):
        self.assertAlmostEqual(_compute_agent_agreement([]), 0.0)


# ---------------------------------------------------------------------------
# 3. Evidence count subscore
# ---------------------------------------------------------------------------

class TestEvidenceScore(unittest.TestCase):

    def test_zero_evidence(self):
        self.assertAlmostEqual(_compute_evidence_score(0), 0.0)

    def test_half_saturation(self):
        half = EVIDENCE_SATURATION // 2
        expected = half / EVIDENCE_SATURATION
        self.assertAlmostEqual(_compute_evidence_score(half), expected, places=4)

    def test_at_saturation(self):
        self.assertAlmostEqual(_compute_evidence_score(EVIDENCE_SATURATION), 1.0)

    def test_above_saturation(self):
        self.assertAlmostEqual(_compute_evidence_score(EVIDENCE_SATURATION + 10), 1.0)

    def test_single_chunk(self):
        expected = 1 / EVIDENCE_SATURATION
        self.assertAlmostEqual(_compute_evidence_score(1), expected, places=4)

    def test_negative_count(self):
        self.assertAlmostEqual(_compute_evidence_score(-1), 0.0)


# ---------------------------------------------------------------------------
# 4. Score-to-label mapping
# ---------------------------------------------------------------------------

class TestScoreToLabel(unittest.TestCase):

    def test_high(self):
        self.assertEqual(_score_to_label(80), "High")
        self.assertEqual(_score_to_label(100), "High")
        self.assertEqual(_score_to_label(95), "High")

    def test_medium(self):
        self.assertEqual(_score_to_label(50), "Medium")
        self.assertEqual(_score_to_label(79), "Medium")
        self.assertEqual(_score_to_label(65), "Medium")

    def test_low(self):
        self.assertEqual(_score_to_label(25), "Low")
        self.assertEqual(_score_to_label(49), "Low")
        self.assertEqual(_score_to_label(30), "Low")

    def test_very_low(self):
        self.assertEqual(_score_to_label(0), "Very Low")
        self.assertEqual(_score_to_label(24), "Very Low")
        self.assertEqual(_score_to_label(10), "Very Low")


# ---------------------------------------------------------------------------
# 5. Overall compute_confidence integration
# ---------------------------------------------------------------------------

class TestComputeConfidence(unittest.TestCase):

    def test_perfect_inputs(self):
        """All subscores at 1.0 → score = 100."""
        retrieval = _make_retrieval_results([1.0] * EVIDENCE_SATURATION)
        agents = _default_agents(confidence=1.0, signal="agree")
        challenger = _make_challenger(risk="low")

        result = compute_confidence(retrieval, agents, challenger)

        self.assertEqual(result.score, 100)
        self.assertEqual(result.label, "High")
        self.assertAlmostEqual(result.retrieval_quality, 1.0)
        self.assertAlmostEqual(result.agent_agreement_score, 1.0)
        self.assertEqual(result.evidence_count, EVIDENCE_SATURATION)
        self.assertAlmostEqual(result.evidence_count_score, 1.0)

    def test_zero_inputs(self):
        """All subscores at 0.0 → score = 0."""
        result = compute_confidence(
            retrieval_results=[],
            agent_outputs=_default_agents(confidence=0.0, signal="disagree"),
            challenger_output=_make_challenger(risk="high"),
        )
        self.assertEqual(result.score, 0)
        self.assertEqual(result.label, "Very Low")

    def test_weighted_formula_exact(self):
        """Verify the exact weighted formula: 0.4R + 0.4A + 0.2E."""
        retrieval = _make_retrieval_results([0.8, 0.6])  # avg=0.7, 2 chunks
        agents = _default_agents(confidence=0.75, signal="agree")  # 1.0*0.75=0.75

        result = compute_confidence(retrieval, agents)

        expected_retrieval = 0.7
        expected_agreement = 0.75
        expected_evidence = 2 / EVIDENCE_SATURATION  # 0.25

        raw = (
            WEIGHT_RETRIEVAL * expected_retrieval
            + WEIGHT_AGREEMENT * expected_agreement
            + WEIGHT_EVIDENCE * expected_evidence
        )
        expected_score = int(round(raw * 100))

        self.assertEqual(result.score, expected_score)
        self.assertAlmostEqual(result.retrieval_quality, expected_retrieval, places=4)
        self.assertAlmostEqual(result.agent_agreement_score, expected_agreement, places=4)
        self.assertEqual(result.evidence_count, 2)

    def test_no_challenger_still_works(self):
        """Challenger is optional — confidence still computes without it."""
        result = compute_confidence(
            retrieval_results=_make_retrieval_results([0.5, 0.5]),
            agent_outputs=_default_agents(),
            challenger_output=None,
        )
        self.assertGreater(result.score, 0)
        self.assertIsNone(result.risk_level)
        self.assertIsNone(result.challenger_json)

    def test_challenger_json_is_stored(self):
        """ChallengerOutput is serialised as JSON for ORM persistence."""
        challenger = _make_challenger(risk="high")
        result = compute_confidence(
            retrieval_results=_make_retrieval_results([0.8]),
            agent_outputs=_default_agents(),
            challenger_output=challenger,
        )
        self.assertEqual(result.risk_level, "high")
        self.assertIsNotNone(result.challenger_json)

        # Verify it deserialises back correctly
        parsed = json.loads(result.challenger_json)
        self.assertEqual(parsed["risk_level"], "high")
        self.assertIn("assumptions", parsed)

    def test_result_maps_to_confidence_response_schema(self):
        """Verify ConfidenceResult has all fields needed by ConfidenceResponse."""
        result = compute_confidence(
            retrieval_results=_make_retrieval_results([0.7, 0.6]),
            agent_outputs=_default_agents(),
            challenger_output=_make_challenger(),
        )
        # ConfidenceResponse fields: score, label, retrieval_quality,
        #                            agent_agreement_score, evidence_count
        self.assertIsInstance(result.score, int)
        self.assertIsInstance(result.label, str)
        self.assertIsInstance(result.retrieval_quality, float)
        self.assertIsInstance(result.agent_agreement_score, float)
        self.assertIsInstance(result.evidence_count, int)

    def test_score_clamped_to_0_100(self):
        """Score never exceeds 0-100 range regardless of inputs."""
        result = compute_confidence(
            retrieval_results=_make_retrieval_results([1.0] * 20),
            agent_outputs=_default_agents(confidence=1.0, signal="agree"),
            challenger_output=_make_challenger(risk="low"),
        )
        self.assertLessEqual(result.score, 100)
        self.assertGreaterEqual(result.score, 0)

    def test_result_has_orm_persistence_fields(self):
        """Verify ConfidenceResult has all extra fields needed by ConfidenceScore ORM."""
        result = compute_confidence(
            retrieval_results=_make_retrieval_results([0.5]),
            agent_outputs=_default_agents(),
            challenger_output=_make_challenger(),
        )
        # Extra ORM fields: evidence_count_score, risk_level, challenger_json
        self.assertIsInstance(result.evidence_count_score, float)
        self.assertIn(result.risk_level, ("low", "medium", "high", None))
        self.assertIsNotNone(result.challenger_json)


if __name__ == "__main__":
    unittest.main(verbosity=2)
