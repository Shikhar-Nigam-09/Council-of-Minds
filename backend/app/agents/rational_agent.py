"""
agents/rational_agent.py
-------------------------
Rational Agent: cost-benefit / decision-theoretic reasoning via Groq.
"""
import logging
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
from langchain_core.output_parsers import PydanticOutputParser

from app.core.config import settings
from app.agents.base import AgentOutput
from app.prompts.rational_prompt import RATIONAL_SYSTEM_PROMPT, RATIONAL_HUMAN_TEMPLATE

logger = logging.getLogger("council_of_minds.agents.rational")

_parser = PydanticOutputParser(pydantic_object=AgentOutput)

_prompt = ChatPromptTemplate.from_messages([
    ("system", RATIONAL_SYSTEM_PROMPT),
    ("human", RATIONAL_HUMAN_TEMPLATE),
])

_llm = ChatGroq(
    model=settings.AGENT_MODEL,
    api_key=settings.GROQ_API_KEY,
    temperature=0.2,
    max_tokens=1024,
)

rational_chain = _prompt | _llm | _parser


from app.core.logging import track_performance
from app.core.resilience import with_retry, with_timeout

@track_performance(task_name="rational_agent")
@with_retry(max_retries=3, base_delay=1.0, max_delay=5.0)
@with_timeout(seconds=20.0)
async def run_rational_agent(context: str, question: str) -> AgentOutput:
    """
    Invoke the Rational Agent asynchronously.

    Parameters
    ----------
    context  : Concatenated retrieved document chunks.
    question : User's original question string.

    Returns
    -------
    AgentOutput with agent_name='rational'.
    """
    logger.info("RationalAgent: invoking chain...")
    result = await rational_chain.ainvoke({"context": context, "question": question})
    logger.info("RationalAgent: completed. confidence=%.2f, signal=%s",
                result.confidence, result.agreement_signal)
    return result
