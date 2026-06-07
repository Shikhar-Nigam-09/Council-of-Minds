"""
agents/base.py
--------------
Shared AgentOutput Pydantic schema used by all 5 Council of Minds agents.

This is the canonical internal output model. It maps 1-to-1 with the
AgentOutputResponse schema (schemas/question.py) defined in Phase 2,
extending it with the raw Groq LLM confidence float for use in the
confidence scoring pipeline.
"""
from typing import List, Literal
from pydantic import BaseModel, Field, field_validator


class AgentOutput(BaseModel):
    """
    Structured output produced by each Council of Minds reasoning agent.

    Fields
    ------
    agent_name       : Identifier of the agent that produced this output.
    perspective      : Main reasoning paragraph (150-300 words).
    key_points       : 3-5 concise bullet points summarising the perspective.
    confidence       : Agent's self-assessed confidence in its answer (0.0-1.0).
    agreement_signal : Whether this agent broadly agrees with a balanced view.
    """

    agent_name: Literal["logical", "rational", "practical", "spiritual", "skeptical"]
    perspective: str = Field(..., min_length=20)
    key_points: List[str] = Field(..., description="At least one key point required.")
    confidence: float = Field(..., ge=0.0, le=1.0)
    agreement_signal: Literal["agree", "partial", "disagree"]

    @field_validator("key_points")
    @classmethod
    def key_points_not_empty(cls, v: List[str]) -> List[str]:
        if not v:
            raise ValueError("key_points must contain at least one item.")
        return v

