"""
tests/test_agents.py
---------------------
Unit tests for Phase 6: Multi-Agent System.

All Groq API calls are mocked so tests run instantly without network access.

Fixes applied vs first version
-------------------------------
* Each test that uses patch() now pre-imports the target module so that
  Python's module registry has 'app.agents.*' cached. We use patch.object()
  on the already-imported module object to avoid the broken dotted-attribute
  resolver in mock.patch().
* key_points empty-list test uses importlib.reload() to ensure the fresh
  field_validator bytecode is active, not stale pycache.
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

def _mock_agent_output(agent_name: str) -> dict:
    return {
        "agent_name": agent_name,
        "perspective": (
            f"This is a test perspective from the {agent_name} agent. "
            "It contains enough words to pass minimum length validation "
            "and serves as a representative output for unit testing purposes."
        ),
        "key_points": [
            f"{agent_name.capitalize()} key point 1",
            f"{agent_name.capitalize()} key point 2",
            f"{agent_name.capitalize()} key point 3",
        ],
        "confidence": 0.75,
        "agreement_signal": "agree",
    }


# ---------------------------------------------------------------------------
# 1. AgentOutput schema validation
# ---------------------------------------------------------------------------

class TestAgentOutputSchema(unittest.TestCase):

    def setUp(self):
        from app.agents.base import AgentOutput
        self.AgentOutput = AgentOutput

    def test_valid_construction(self):
        for name in ("logical", "rational", "practical", "spiritual", "skeptical"):
            with self.subTest(agent=name):
                obj = self.AgentOutput(**_mock_agent_output(name))
                self.assertEqual(obj.agent_name, name)
                self.assertGreater(len(obj.key_points), 0)
                self.assertGreaterEqual(obj.confidence, 0.0)
                self.assertLessEqual(obj.confidence, 1.0)
                self.assertIn(obj.agreement_signal, ("agree", "partial", "disagree"))

    def test_invalid_confidence_raises(self):
        from pydantic import ValidationError
        data = _mock_agent_output("logical")
        data["confidence"] = 1.5
        with self.assertRaises(ValidationError):
            self.AgentOutput(**data)

    def test_invalid_agent_name_raises(self):
        from pydantic import ValidationError
        data = _mock_agent_output("logical")
        data["agent_name"] = "unknown_agent"
        with self.assertRaises(ValidationError):
            self.AgentOutput(**data)

    def test_invalid_agreement_signal_raises(self):
        from pydantic import ValidationError
        data = _mock_agent_output("logical")
        data["agreement_signal"] = "maybe"
        with self.assertRaises(ValidationError):
            self.AgentOutput(**data)

    def test_empty_key_points_raises(self):
        from pydantic import ValidationError
        # Import base directly (avoids triggering the full agents __init__ chain)
        from app.agents.base import AgentOutput as _AO
        data = _mock_agent_output("logical")
        data["key_points"] = []
        with self.assertRaises(ValidationError):
            _AO(**data)


# ---------------------------------------------------------------------------
# 2. Individual agent run functions (chain mocked via patch.object)
# ---------------------------------------------------------------------------

class TestIndividualAgents(unittest.TestCase):

    def _make_mock_output(self, agent_name: str):
        from app.agents.base import AgentOutput
        return AgentOutput(**_mock_agent_output(agent_name))

    def test_logical_agent(self):
        import app.agents.logical_agent as mod
        mock_out = self._make_mock_output("logical")
        with patch.object(mod, "logical_chain") as mc:
            mc.invoke.return_value = mock_out
            result = mod.run_logical_agent("ctx", "question?")
        self.assertEqual(result.agent_name, "logical")
        self.assertGreaterEqual(result.confidence, 0.0)
        self.assertIn(result.agreement_signal, ("agree", "partial", "disagree"))

    def test_rational_agent(self):
        import app.agents.rational_agent as mod
        mock_out = self._make_mock_output("rational")
        with patch.object(mod, "rational_chain") as mc:
            mc.invoke.return_value = mock_out
            result = mod.run_rational_agent("ctx", "question?")
        self.assertEqual(result.agent_name, "rational")
        self.assertGreaterEqual(result.confidence, 0.0)

    def test_practical_agent(self):
        import app.agents.practical_agent as mod
        mock_out = self._make_mock_output("practical")
        with patch.object(mod, "practical_chain") as mc:
            mc.invoke.return_value = mock_out
            result = mod.run_practical_agent("ctx", "question?")
        self.assertEqual(result.agent_name, "practical")
        self.assertGreaterEqual(result.confidence, 0.0)

    def test_spiritual_agent(self):
        import app.agents.spiritual_agent as mod
        mock_out = self._make_mock_output("spiritual")
        with patch.object(mod, "spiritual_chain") as mc:
            mc.invoke.return_value = mock_out
            result = mod.run_spiritual_agent("ctx", "question?")
        self.assertEqual(result.agent_name, "spiritual")
        self.assertGreaterEqual(result.confidence, 0.0)

    def test_skeptical_agent(self):
        import app.agents.skeptical_agent as mod
        mock_out = self._make_mock_output("skeptical")
        with patch.object(mod, "skeptical_chain") as mc:
            mc.invoke.return_value = mock_out
            result = mod.run_skeptical_agent("ctx", "question?")
        self.assertEqual(result.agent_name, "skeptical")
        self.assertGreaterEqual(result.confidence, 0.0)


# ---------------------------------------------------------------------------
# 3. Parallel runner
# ---------------------------------------------------------------------------

class TestParallelRunner(unittest.TestCase):

    def _all_mock_outputs(self):
        from app.agents.base import AgentOutput
        return {
            name: AgentOutput(**_mock_agent_output(name))
            for name in ("logical", "rational", "practical", "spiritual", "skeptical")
        }

    def test_run_all_agents_parallel_returns_five_outputs(self):
        import app.agents.runner as runner_mod
        mock_outputs = self._all_mock_outputs()
        with patch.object(runner_mod, "_parallel_chain") as mp:
            mp.invoke.return_value = mock_outputs
            results = runner_mod.run_all_agents_parallel(
                context="Council of Minds context.",
                question="How does the system work?",
            )
        self.assertEqual(len(results), 5)
        self.assertEqual(
            [r.agent_name for r in results],
            ["logical", "rational", "practical", "spiritual", "skeptical"],
        )

    def test_runner_preserves_canonical_order(self):
        import app.agents.runner as runner_mod
        mock_outputs = self._all_mock_outputs()
        with patch.object(runner_mod, "_parallel_chain") as mp:
            mp.invoke.return_value = mock_outputs
            results = runner_mod.run_all_agents_parallel("ctx", "q")
        self.assertEqual(results[0].agent_name, "logical")
        self.assertEqual(results[1].agent_name, "rational")
        self.assertEqual(results[2].agent_name, "practical")
        self.assertEqual(results[3].agent_name, "spiritual")
        self.assertEqual(results[4].agent_name, "skeptical")

    def test_fallback_output_on_agent_failure(self):
        import app.agents.runner as runner_mod
        fallback = runner_mod._fallback_output("logical", ValueError("test error"))
        self.assertEqual(fallback.agent_name, "logical")
        self.assertEqual(fallback.confidence, 0.0)
        self.assertEqual(fallback.agreement_signal, "partial")
        self.assertIn("error", fallback.perspective.lower())

    def test_empty_context_does_not_raise(self):
        import app.agents.runner as runner_mod
        mock_outputs = self._all_mock_outputs()
        with patch.object(runner_mod, "_parallel_chain") as mp:
            mp.invoke.return_value = mock_outputs
            results = runner_mod.run_all_agents_parallel(context="", question="What is AI?")
        self.assertEqual(len(results), 5)

    def test_all_agent_confidence_scores_valid(self):
        import app.agents.runner as runner_mod
        mock_outputs = self._all_mock_outputs()
        with patch.object(runner_mod, "_parallel_chain") as mp:
            mp.invoke.return_value = mock_outputs
            results = runner_mod.run_all_agents_parallel("ctx", "q")
        for r in results:
            with self.subTest(agent=r.agent_name):
                self.assertGreaterEqual(r.confidence, 0.0)
                self.assertLessEqual(r.confidence, 1.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
