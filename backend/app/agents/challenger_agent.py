"""
agents/challenger_agent.py
---------------------------
Challenger Agent: audits the Aggregator's final answer for biases, hidden
assumptions, missing information, and risks.

Uses llama-3.3-70b-versatile via Groq for rigorous critical analysis.

The ChallengerOutput schema maps 1-to-1 to the ChallengerResponse
(schemas/question.py) defined in Phase 2.
"""
import asyncio
import logging
from typing import Dict, List, Literal

from pydantic import BaseModel, Field, field_validator
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from langchain_groq import ChatGroq

from app.core.config import settings
from app.agents.base import AgentOutput
from app.prompts.challenger_prompt import (
    CHALLENGER_SYSTEM_PROMPT,
    CHALLENGER_HUMAN_TEMPLATE,
)

logger = logging.getLogger("council_of_minds.agents.challenger")


# ---------------------------------------------------------------------------
# Output schema
# ---------------------------------------------------------------------------

class ChallengerOutput(BaseModel):
    """
    Structured output from the Challenger agent.

    Maps 1-to-1 to ChallengerResponse (schemas/question.py):
      - assumptions      -> ChallengerResponse.assumptions
      - missing_info     -> ChallengerResponse.missing_info
      - alternative_views -> ChallengerResponse.alternative_views
      - risk_level       -> ChallengerResponse.risk_level
      - challenger_note  -> ChallengerResponse.challenger_note
    """

    assumptions: List[str] = Field(
        ...,
        description="Hidden assumptions the final answer relies on.",
    )
    missing_info: List[str] = Field(
        ...,
        description="Specific missing information that could change the conclusion.",
    )
    alternative_views: List[str] = Field(
        ...,
        description="Alternative viewpoints underrepresented in the final answer.",
    )
    risk_level: Literal["low", "medium", "high"] = Field(
        ...,
        description="Overall risk of acting on the final answer as-is.",
    )
    challenger_note: str = Field(
        ...,
        min_length=10,
        description="Concise summary of the most critical audit finding.",
    )

    @field_validator("assumptions")
    @classmethod
    def assumptions_not_empty(cls, v: List[str]) -> List[str]:
        if not v:
            raise ValueError("assumptions must contain at least one item.")
        return v


# ---------------------------------------------------------------------------
# LangChain LCEL chain
# ---------------------------------------------------------------------------

_parser = PydanticOutputParser(pydantic_object=ChallengerOutput)

_prompt = ChatPromptTemplate.from_messages([
    ("system", CHALLENGER_SYSTEM_PROMPT),
    ("human", CHALLENGER_HUMAN_TEMPLATE),
])

_llm = ChatGroq(
    model=settings.AGGREGATOR_MODEL,
    api_key=settings.GROQ_API_KEY,
    temperature=0.2,
    max_tokens=1536,
)

challenger_chain = _prompt | _llm | _parser


# ---------------------------------------------------------------------------
# Helper: build prompt variables
# ---------------------------------------------------------------------------

def _build_challenger_inputs(
    context: str,
    question: str,
    final_answer: str,
    dominant_perspective: str,
    agent_outputs: List[AgentOutput],
) -> dict:
    """
    Flatten agent outputs into the template variables expected by
    CHALLENGER_HUMAN_TEMPLATE.
    """
    by_name = {ao.agent_name: ao for ao in agent_outputs}

    def _summary(name: str) -> str:
        ao = by_name[name]
        points = "; ".join(ao.key_points[:3])
        return f"{points}"

    return {
        "context": context or "(No document context available)",
        "question": question,
        "final_answer": final_answer,
        "dominant_perspective": dominant_perspective,
        "logical_signal": by_name["logical"].agreement_signal,
        "logical_confidence": f"{by_name['logical'].confidence:.2f}",
        "logical_summary": _summary("logical"),
        "rational_signal": by_name["rational"].agreement_signal,
        "rational_confidence": f"{by_name['rational'].confidence:.2f}",
        "rational_summary": _summary("rational"),
        "practical_signal": by_name["practical"].agreement_signal,
        "practical_confidence": f"{by_name['practical'].confidence:.2f}",
        "practical_summary": _summary("practical"),
        "spiritual_signal": by_name["spiritual"].agreement_signal,
        "spiritual_confidence": f"{by_name['spiritual'].confidence:.2f}",
        "spiritual_summary": _summary("spiritual"),
        "skeptical_signal": by_name["skeptical"].agreement_signal,
        "skeptical_confidence": f"{by_name['skeptical'].confidence:.2f}",
        "skeptical_summary": _summary("skeptical"),
    }


# ---------------------------------------------------------------------------
# Public interface
# ---------------------------------------------------------------------------

from app.core.logging import track_performance
from app.core.resilience import with_retry, with_timeout

@track_performance(task_name="challenger_agent")
@with_retry(max_retries=3, base_delay=1.0, max_delay=5.0)
@with_timeout(seconds=30.0)
async def run_challenger(
    context: str,
    question: str,
    aggregator_answer: str,
    aggregator_dominant_perspective: str,
    agent_outputs: List[AgentOutput]
) -> ChallengerOutput:
    """
    Invoke the Challenger asynchronously.
    """
    # 1) Format inputs
    logger.info("Challenger: formatting prompt inputs...")
    inputs = _build_challenger_inputs(
        context, question, aggregator_answer, aggregator_dominant_perspective, agent_outputs
    )

    # 2) Execute chain
    logger.info("Challenger: invoking LLM chain...")
    result = await challenger_chain.ainvoke(inputs)

    logger.info(
        "Challenger: completed. risk_level=%s, assumptions=%d, missing=%d",
        result.risk_level,
        len(result.assumptions),
        len(result.missing_info),
    )
    return result
