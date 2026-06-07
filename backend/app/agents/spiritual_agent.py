"""
agents/spiritual_agent.py
--------------------------
Spiritual Agent: values-aligned, ethics-focused reasoning via Groq.
"""
import logging
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
from langchain_core.output_parsers import PydanticOutputParser

from app.core.config import settings
from app.agents.base import AgentOutput
from app.prompts.spiritual_prompt import SPIRITUAL_SYSTEM_PROMPT, SPIRITUAL_HUMAN_TEMPLATE

logger = logging.getLogger("council_of_minds.agents.spiritual")

_parser = PydanticOutputParser(pydantic_object=AgentOutput)

_prompt = ChatPromptTemplate.from_messages([
    ("system", SPIRITUAL_SYSTEM_PROMPT),
    ("human", SPIRITUAL_HUMAN_TEMPLATE),
])

_llm = ChatGroq(
    model=settings.AGENT_MODEL,
    api_key=settings.GROQ_API_KEY,
    temperature=0.3,   # slightly higher for reflective, nuanced output
    max_tokens=1024,
)

spiritual_chain = _prompt | _llm | _parser


from app.core.logging import track_performance
from app.core.resilience import with_retry, with_timeout

@track_performance(task_name="spiritual_agent")
@with_retry(max_retries=3, base_delay=1.0, max_delay=5.0)
@with_timeout(seconds=20.0)
async def run_spiritual_agent(context: str, question: str) -> AgentOutput:
    """
    Invoke the Spiritual Agent asynchronously.

    Parameters
    ----------
    context  : Concatenated retrieved document chunks.
    question : User's original question string.

    Returns
    -------
    AgentOutput with agent_name='spiritual'.
    """
    logger.info("SpiritualAgent: invoking chain...")
    result = await spiritual_chain.ainvoke({"context": context, "question": question})
    logger.info("SpiritualAgent: completed. confidence=%.2f, signal=%s",
                result.confidence, result.agreement_signal)
    return result
