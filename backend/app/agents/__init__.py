"""
agents/__init__.py
------------------
Exports the shared AgentOutput schema, the parallel agent runner,
and the Aggregator + Challenger agents.
"""
from app.agents.base import AgentOutput
from app.agents.runner import run_all_agents_parallel
from app.agents.aggregator_agent import AggregatorOutput, run_aggregator
from app.agents.challenger_agent import ChallengerOutput, run_challenger

__all__ = [
    "AgentOutput",
    "run_all_agents_parallel",
    "AggregatorOutput",
    "run_aggregator",
    "ChallengerOutput",
    "run_challenger",
]

