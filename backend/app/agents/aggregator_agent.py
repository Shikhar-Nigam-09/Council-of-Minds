"""
agents/aggregator_agent.py
---------------------------
Aggregator Agent: synthesises all 5 agent perspectives into a single
unified final answer, weighted by the user's custom agent weights.

Uses llama-3.3-70b-versatile via Groq for high-quality synthesis.

The AggregatorOutput schema maps to the FinalAnswerResponse
(schemas/question.py) defined in Phase 2.
"""
import asyncio
import json
import logging
from typing import Dict, List, Literal

from pydantic import BaseModel, Field
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from langchain_groq import ChatGroq

from app.core.config import settings
from app.agents.base import AgentOutput
from app.prompts.aggregator_prompt import (
    AGGREGATOR_SYSTEM_PROMPT,
    AGGREGATOR_HUMAN_TEMPLATE,
)

logger = logging.getLogger("council_of_minds.agents.aggregator")


# ---------------------------------------------------------------------------
# Output schema
# ---------------------------------------------------------------------------

class AggregatorOutput(BaseModel):
    """
    Structured output from the Aggregator agent.

    Maps to FinalAnswerResponse (schemas/question.py):
      - final_answer       -> FinalAnswerResponse.text
      - dominant_perspective -> FinalAnswerResponse.dominant_perspective
      - synthesis_notes    -> internal logging / debugging only
    """

    final_answer: str = Field(
        ...,
        min_length=50,
        description="Unified answer integrating all 5 agent perspectives.",
    )
    dominant_perspective: Literal[
        "logical", "rational", "practical", "spiritual", "skeptical"
    ] = Field(
        ...,
        description="Agent whose reasoning most influenced the final answer.",
    )
    synthesis_notes: str = Field(
        ...,
        description="Brief explanation of how perspectives were reconciled.",
    )


# ---------------------------------------------------------------------------
# LangChain LCEL chain
# ---------------------------------------------------------------------------

_parser = PydanticOutputParser(pydantic_object=AggregatorOutput)

_prompt = ChatPromptTemplate.from_messages([
    ("system", AGGREGATOR_SYSTEM_PROMPT),
    ("human", AGGREGATOR_HUMAN_TEMPLATE),
])

_llm = ChatGroq(
    model=settings.AGGREGATOR_MODEL,
    api_key=settings.GROQ_API_KEY,
    temperature=0.3,
    max_tokens=2048,
)

aggregator_chain = _prompt | _llm | _parser


# ---------------------------------------------------------------------------
# Helper: build prompt variables from agent outputs
# ---------------------------------------------------------------------------

def _build_aggregator_inputs(
    context: str,
    question: str,
    agent_outputs: List[AgentOutput],
    weights: Dict[str, int],
) -> dict:
    """
    Flatten the 5 AgentOutput objects into the template variables expected
    by AGGREGATOR_HUMAN_TEMPLATE.
    """
    by_name = {ao.agent_name: ao for ao in agent_outputs}
    weights_str = json.dumps(weights, indent=2)

    return {
        "context": context or "(No document context available)",
        "question": question,
        "weights": weights_str,
        "logical_perspective": by_name["logical"].perspective,
        "logical_confidence": f"{by_name['logical'].confidence:.2f}",
        "rational_perspective": by_name["rational"].perspective,
        "rational_confidence": f"{by_name['rational'].confidence:.2f}",
        "practical_perspective": by_name["practical"].perspective,
        "practical_confidence": f"{by_name['practical'].confidence:.2f}",
        "spiritual_perspective": by_name["spiritual"].perspective,
        "spiritual_confidence": f"{by_name['spiritual'].confidence:.2f}",
        "skeptical_perspective": by_name["skeptical"].perspective,
        "skeptical_confidence": f"{by_name['skeptical'].confidence:.2f}",
    }


# ---------------------------------------------------------------------------
# Public interface
# ---------------------------------------------------------------------------

from app.core.logging import track_performance
from app.core.resilience import with_retry, with_timeout

@track_performance(task_name="aggregator_agent")
@with_retry(max_retries=3, base_delay=1.0, max_delay=5.0)
@with_timeout(seconds=45.0)
async def run_aggregator(
    context: str,
    question: str,
    agent_outputs: List[AgentOutput],
    weights: Dict[str, int]
) -> AggregatorOutput:
    """
    Invoke the Aggregator asynchronously.

    Parameters
    ----------
    context       : Concatenated retrieved document chunks.
    question      : User's original question.
    agent_outputs : List of 5 AgentOutput instances (canonical order).
    weights       : User weights dict, e.g. {"logical": 30, ...}.

    Returns
    -------
    AggregatorOutput with the synthesised final answer.
    """
    # 1) Format the inputs
    logger.info("Aggregator: formatting dynamic prompt inputs...")
    inputs = _build_aggregator_inputs(context, question, agent_outputs, weights)

    # 2) Execute the chain
    logger.info("Aggregator: invoking LLM chain...")
    result = await aggregator_chain.ainvoke(inputs)

    logger.info(
        "Aggregator: completed. dominant=%s, answer_len=%d",
        result.dominant_perspective,
        len(result.final_answer),
    )
    return result


async def run_aggregator_async(
    context: str,
    question: str,
    agent_outputs: List[AgentOutput],
    weights: Dict[str, int],
) -> AggregatorOutput:
    """Async wrapper — offloads to thread pool."""
    logger.info("Aggregator: dispatching via asyncio.to_thread...")
    return await asyncio.to_thread(
        run_aggregator, context, question, agent_outputs, weights
    )
