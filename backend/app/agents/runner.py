"""
agents/runner.py
----------------
Parallel agent orchestrator for the Council of Minds multi-agent system.

All 5 agents run simultaneously using LangChain's RunnableParallel so that
total latency equals the slowest single agent rather than the sum of all five.

The runner also handles per-agent error isolation: if one agent's Groq call
fails (rate limit, parse error, network timeout), the others still complete and
a fallback AgentOutput is returned for the failed agent rather than crashing
the entire pipeline.
"""

import asyncio
import logging
from typing import Dict, List

from langchain_core.runnables import RunnableParallel, RunnableLambda

from app.agents.base import AgentOutput
from app.agents.logical_agent import run_logical_agent
from app.agents.rational_agent import run_rational_agent
from app.agents.practical_agent import run_practical_agent
from app.agents.spiritual_agent import run_spiritual_agent
from app.agents.skeptical_agent import run_skeptical_agent

logger = logging.getLogger("council_of_minds.agents.runner")

# ---------------------------------------------------------------------------
# Fallback factory
# ---------------------------------------------------------------------------

def _fallback_output(agent_name: str, error: Exception) -> AgentOutput:
    """Return a safe fallback AgentOutput when an individual agent chain fails."""
    logger.error("AgentRunner: %s agent failed — %s", agent_name, error, exc_info=True)
    return AgentOutput(
        agent_name=agent_name,
        perspective=(
            f"The {agent_name} agent encountered an error and could not produce "
            f"a reasoned response at this time. Error: {type(error).__name__}."
        ),
        key_points=["Agent unavailable due to an internal error."],
        confidence=0.0,
        agreement_signal="partial",
    )


# ---------------------------------------------------------------------------
# Public interface
# ---------------------------------------------------------------------------

async def run_all_agents_parallel(context: str, question: str) -> List[AgentOutput]:
    """
    Execute all 5 Council of Minds agents simultaneously via asyncio.gather.

    Parameters
    ----------
    context  : Concatenated text of retrieved document chunks (may be empty
               string if the user has no indexed documents).
    question : The original user question string.

    Returns
    -------
    List[AgentOutput]
        A list of 5 AgentOutput instances in the canonical order:
        [logical, rational, practical, spiritual, skeptical].
        Failed agents return a fallback AgentOutput with confidence=0.0.
    """
    logger.info("AgentRunner: starting asyncio.gather execution for all 5 agents...")
    ctx = context or "(No document context available)"
    
    async def _safe_run(agent_name: str, fn) -> AgentOutput:
        try:
            return await fn(ctx, question)
        except Exception as exc:
            return _fallback_output(agent_name, exc)

    # Launch all 5 async calls concurrently
    results = await asyncio.gather(
        _safe_run("logical", run_logical_agent),
        _safe_run("rational", run_rational_agent),
        _safe_run("practical", run_practical_agent),
        _safe_run("spiritual", run_spiritual_agent),
        _safe_run("skeptical", run_skeptical_agent)
    )

    ordered = list(results)

    agent_summary = ", ".join(
        f"{r.agent_name}={r.confidence:.2f}" for r in ordered
    )
    logger.info("AgentRunner: all agents completed. Confidences: %s", agent_summary)
    return ordered
