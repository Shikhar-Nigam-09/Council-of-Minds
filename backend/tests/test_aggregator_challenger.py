"""
tests/test_aggregator_challenger.py
------------------------------------
Unit tests for Phase 7: Aggregator + Challenger agents.

All Groq API calls are mocked via patch.object so tests run instantly
without network access or API credits.

Tests verify:
  - AggregatorOutput schema validation
  - ChallengerOutput schema validation
  - Aggregator run function with mocked chain
  - Challenger run function with mocked chain
  - Input builder helpers produce correct template variables
  - Full pipeline flow: 5 agents -> Aggregator -> Challenger
  - Edge cases: fallback agents, empty context
"""

import sys
import os
import unittest
from unittest.mock import patch

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _mock_agent_output(agent_name: str):
    """Build a valid AgentOutput for testing."""
    from app.agents.base import AgentOutput
    return AgentOutput(
        agent_name=agent_name,
        perspective=(
            f"This is the {agent_name} agent's perspective on the question. "
            "It provides a thorough analysis based on the available context "
            "and the agent's specialized reasoning framework."
        ),
        key_points=[
            f"{agent_name.capitalize()} point 1",
            f"{agent_name.capitalize()} point 2",
            f"{agent_name.capitalize()} point 3",
        ],
        confidence=0.75,
        agreement_signal="agree",
    )


def _all_agent_outputs():
    """Return a list of 5 mock AgentOutputs in canonical order."""
    return [
        _mock_agent_output(name)
        for name in ("logical", "rational", "practical", "spiritual", "skeptical")
    ]


def _mock_aggregator_output():
    """Build a valid AggregatorOutput for testing."""
    from app.agents.aggregator_agent import AggregatorOutput
    return AggregatorOutput(
        final_answer=(
            "Based on a comprehensive analysis integrating logical evidence, "
            "rational cost-benefit evaluation, practical implementation steps, "
            "spiritual value alignment, and skeptical risk assessment, the "
            "Council of Minds recommends the following approach. The logical "
            "and rational perspectives converge on a data-driven solution, "
            "while the practical agent confirms feasibility within current "
            "resource constraints. The spiritual perspective highlights the "
            "importance of ethical considerations, and the skeptical agent "
            "raises valid concerns about long-term sustainability."
        ),
        dominant_perspective="logical",
        synthesis_notes="Logical and rational perspectives aligned strongly; "
                        "practical confirmed feasibility.",
    )


def _mock_challenger_output():
    """Build a valid ChallengerOutput for testing."""
    from app.agents.challenger_agent import ChallengerOutput
    return ChallengerOutput(
        assumptions=[
            "Assumes current data remains representative of future conditions.",
            "Assumes resource availability will not change significantly.",
            "Assumes all stakeholders will cooperate with the proposed plan.",
        ],
        missing_info=[
            "No long-term cost projection beyond 12 months.",
            "Missing competitive landscape analysis.",
        ],
        alternative_views=[
            "A more conservative phased approach could reduce initial risk.",
            "Community-driven governance was not considered.",
        ],
        risk_level="medium",
        challenger_note=(
            "The final answer relies heavily on optimistic resource assumptions "
            "without addressing potential supply chain disruptions."
        ),
    )


DEFAULT_WEIGHTS = {
    "logical": 20, "rational": 20, "practical": 20,
    "spiritual": 20, "skeptical": 20,
}


# ---------------------------------------------------------------------------
# 1. AggregatorOutput schema validation
# ---------------------------------------------------------------------------

class TestAggregatorOutputSchema(unittest.TestCase):

    def test_valid_construction(self):
        obj = _mock_aggregator_output()
        self.assertIn(obj.dominant_perspective,
                      ("logical", "rational", "practical", "spiritual", "skeptical"))
        self.assertGreater(len(obj.final_answer), 50)
        self.assertIsInstance(obj.synthesis_notes, str)

    def test_invalid_dominant_perspective_raises(self):
        from pydantic import ValidationError
        from app.agents.aggregator_agent import AggregatorOutput
        with self.assertRaises(ValidationError):
            AggregatorOutput(
                final_answer="x" * 60,
                dominant_perspective="unknown",
                synthesis_notes="test",
            )

    def test_short_final_answer_raises(self):
        from pydantic import ValidationError
        from app.agents.aggregator_agent import AggregatorOutput
        with self.assertRaises(ValidationError):
            AggregatorOutput(
                final_answer="Too short",
                dominant_perspective="logical",
                synthesis_notes="test",
            )


# ---------------------------------------------------------------------------
# 2. ChallengerOutput schema validation
# ---------------------------------------------------------------------------

class TestChallengerOutputSchema(unittest.TestCase):

    def test_valid_construction(self):
        obj = _mock_challenger_output()
        self.assertIn(obj.risk_level, ("low", "medium", "high"))
        self.assertGreater(len(obj.assumptions), 0)
        self.assertIsInstance(obj.challenger_note, str)

    def test_invalid_risk_level_raises(self):
        from pydantic import ValidationError
        from app.agents.challenger_agent import ChallengerOutput
        with self.assertRaises(ValidationError):
            ChallengerOutput(
                assumptions=["test"],
                missing_info=["test"],
                alternative_views=["test"],
                risk_level="extreme",
                challenger_note="This is a test note for validation.",
            )

    def test_empty_assumptions_raises(self):
        from pydantic import ValidationError
        from app.agents.challenger_agent import ChallengerOutput
        with self.assertRaises(ValidationError):
            ChallengerOutput(
                assumptions=[],
                missing_info=["test"],
                alternative_views=["test"],
                risk_level="low",
                challenger_note="This is a test note for validation.",
            )

    def test_short_challenger_note_raises(self):
        from pydantic import ValidationError
        from app.agents.challenger_agent import ChallengerOutput
        with self.assertRaises(ValidationError):
            ChallengerOutput(
                assumptions=["test"],
                missing_info=[],
                alternative_views=[],
                risk_level="low",
                challenger_note="short",
            )


# ---------------------------------------------------------------------------
# 3. Aggregator run function (chain mocked)
# ---------------------------------------------------------------------------

class TestAggregatorAgent(unittest.TestCase):

    def test_run_aggregator_returns_valid_output(self):
        import app.agents.aggregator_agent as mod
        mock_out = _mock_aggregator_output()
        with patch.object(mod, "aggregator_chain") as mc:
            mc.invoke.return_value = mock_out
            result = mod.run_aggregator(
                context="Test document context.",
                question="What is the best approach?",
                agent_outputs=_all_agent_outputs(),
                weights=DEFAULT_WEIGHTS,
            )
        self.assertIsNotNone(result)
        self.assertEqual(result.dominant_perspective, "logical")
        self.assertGreater(len(result.final_answer), 50)

    def test_run_aggregator_passes_correct_inputs(self):
        import app.agents.aggregator_agent as mod
        mock_out = _mock_aggregator_output()
        with patch.object(mod, "aggregator_chain") as mc:
            mc.invoke.return_value = mock_out
            mod.run_aggregator(
                context="Context here.",
                question="Test question?",
                agent_outputs=_all_agent_outputs(),
                weights={"logical": 40, "rational": 20, "practical": 15,
                         "spiritual": 15, "skeptical": 10},
            )
            call_args = mc.invoke.call_args[0][0]
            self.assertIn("Context here.", call_args["context"])
            self.assertIn("Test question?", call_args["question"])
            self.assertIn("40", call_args["weights"])
            self.assertIn("0.75", call_args["logical_confidence"])

    def test_build_aggregator_inputs_helper(self):
        from app.agents.aggregator_agent import _build_aggregator_inputs
        inputs = _build_aggregator_inputs(
            context="Doc text",
            question="Q?",
            agent_outputs=_all_agent_outputs(),
            weights=DEFAULT_WEIGHTS,
        )
        self.assertEqual(inputs["question"], "Q?")
        self.assertIn("Doc text", inputs["context"])
        for name in ("logical", "rational", "practical", "spiritual", "skeptical"):
            self.assertIn(f"{name}_perspective", inputs)
            self.assertIn(f"{name}_confidence", inputs)


# ---------------------------------------------------------------------------
# 4. Challenger run function (chain mocked)
# ---------------------------------------------------------------------------

class TestChallengerAgent(unittest.TestCase):

    def test_run_challenger_returns_valid_output(self):
        import app.agents.challenger_agent as mod
        mock_out = _mock_challenger_output()
        with patch.object(mod, "challenger_chain") as mc:
            mc.invoke.return_value = mock_out
            result = mod.run_challenger(
                context="Test context.",
                question="What is the best approach?",
                final_answer="The best approach is to proceed with caution.",
                dominant_perspective="logical",
                agent_outputs=_all_agent_outputs(),
            )
        self.assertIsNotNone(result)
        self.assertEqual(result.risk_level, "medium")
        self.assertGreater(len(result.assumptions), 0)
        self.assertIsInstance(result.challenger_note, str)

    def test_run_challenger_passes_correct_inputs(self):
        import app.agents.challenger_agent as mod
        mock_out = _mock_challenger_output()
        with patch.object(mod, "challenger_chain") as mc:
            mc.invoke.return_value = mock_out
            mod.run_challenger(
                context="My context.",
                question="My question?",
                final_answer="The synthesised answer.",
                dominant_perspective="rational",
                agent_outputs=_all_agent_outputs(),
            )
            call_args = mc.invoke.call_args[0][0]
            self.assertIn("My context.", call_args["context"])
            self.assertIn("My question?", call_args["question"])
            self.assertEqual(call_args["dominant_perspective"], "rational")
            self.assertIn("The synthesised answer.", call_args["final_answer"])

    def test_build_challenger_inputs_helper(self):
        from app.agents.challenger_agent import _build_challenger_inputs
        inputs = _build_challenger_inputs(
            context="Doc text",
            question="Q?",
            final_answer="Answer text.",
            dominant_perspective="practical",
            agent_outputs=_all_agent_outputs(),
        )
        self.assertEqual(inputs["question"], "Q?")
        self.assertEqual(inputs["dominant_perspective"], "practical")
        self.assertIn("Answer text.", inputs["final_answer"])
        for name in ("logical", "rational", "practical", "spiritual", "skeptical"):
            self.assertIn(f"{name}_signal", inputs)
            self.assertIn(f"{name}_confidence", inputs)
            self.assertIn(f"{name}_summary", inputs)


# ---------------------------------------------------------------------------
# 5. Full pipeline: 5 agents -> Aggregator -> Challenger
# ---------------------------------------------------------------------------

class TestFullPipeline(unittest.TestCase):
    """
    Verify the pipeline flow with all chains mocked:
    5 AgentOutputs -> Aggregator -> AggregatorOutput -> Challenger -> ChallengerOutput
    """

    def test_end_to_end_pipeline(self):
        import app.agents.aggregator_agent as agg_mod
        import app.agents.challenger_agent as chal_mod

        agents = _all_agent_outputs()
        agg_out = _mock_aggregator_output()
        chal_out = _mock_challenger_output()

        # Step 1: Aggregator
        with patch.object(agg_mod, "aggregator_chain") as mc_agg:
            mc_agg.invoke.return_value = agg_out
            agg_result = agg_mod.run_aggregator(
                context="Pipeline context.",
                question="Pipeline question?",
                agent_outputs=agents,
                weights=DEFAULT_WEIGHTS,
            )

        self.assertEqual(agg_result.dominant_perspective, "logical")

        # Step 2: Challenger (uses Aggregator output)
        with patch.object(chal_mod, "challenger_chain") as mc_chal:
            mc_chal.invoke.return_value = chal_out
            chal_result = chal_mod.run_challenger(
                context="Pipeline context.",
                question="Pipeline question?",
                final_answer=agg_result.final_answer,
                dominant_perspective=agg_result.dominant_perspective,
                agent_outputs=agents,
            )

        self.assertEqual(chal_result.risk_level, "medium")
        self.assertGreater(len(chal_result.assumptions), 0)
        self.assertIsInstance(chal_result.challenger_note, str)

    def test_pipeline_with_empty_context(self):
        import app.agents.aggregator_agent as agg_mod
        import app.agents.challenger_agent as chal_mod

        agents = _all_agent_outputs()
        agg_out = _mock_aggregator_output()
        chal_out = _mock_challenger_output()

        with patch.object(agg_mod, "aggregator_chain") as mc_agg:
            mc_agg.invoke.return_value = agg_out
            agg_result = agg_mod.run_aggregator(
                context="",
                question="No docs question?",
                agent_outputs=agents,
                weights=DEFAULT_WEIGHTS,
            )
            # Verify empty context was replaced with fallback text
            call_args = mc_agg.invoke.call_args[0][0]
            self.assertIn("No document context", call_args["context"])

        with patch.object(chal_mod, "challenger_chain") as mc_chal:
            mc_chal.invoke.return_value = chal_out
            chal_result = chal_mod.run_challenger(
                context="",
                question="No docs question?",
                final_answer=agg_result.final_answer,
                dominant_perspective=agg_result.dominant_perspective,
                agent_outputs=agents,
            )
            call_args = mc_chal.invoke.call_args[0][0]
            self.assertIn("No document context", call_args["context"])

        self.assertIsNotNone(chal_result)

    def test_pipeline_with_uneven_weights(self):
        import app.agents.aggregator_agent as agg_mod

        agents = _all_agent_outputs()
        agg_out = _mock_aggregator_output()
        heavy_weights = {
            "logical": 60, "rational": 10, "practical": 10,
            "spiritual": 10, "skeptical": 10,
        }

        with patch.object(agg_mod, "aggregator_chain") as mc_agg:
            mc_agg.invoke.return_value = agg_out
            agg_mod.run_aggregator(
                context="Ctx",
                question="Q?",
                agent_outputs=agents,
                weights=heavy_weights,
            )
            call_args = mc_agg.invoke.call_args[0][0]
            self.assertIn("60", call_args["weights"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
