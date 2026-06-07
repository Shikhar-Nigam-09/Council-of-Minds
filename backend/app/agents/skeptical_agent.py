"""
agents/skeptical_agent.py
--------------------------
Skeptical Agent: devil's advocate, risk-exposure reasoning via Groq.
"""
import logging
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
from langchain_core.output_parsers import PydanticOutputParser

from app.core.config import settings
from app.agents.base import AgentOutput
from app.prompts.skeptical_prompt import SKEPTICAL_SYSTEM_PROMPT, SKEPTICAL_HUMAN_TEMPLATE

logger = logging.getLogger("council_of_minds.agents.skeptical")

_parser = PydanticOutputParser(pydantic_object=AgentOutput)

_prompt = ChatPromptTemplate.from_messages([
    ("system", SKEPTICAL_SYSTEM_PROMPT),
    ("human", SKEPTICAL_HUMAN_TEMPLATE),
])

_llm = ChatGroq(
    model=settings.AGENT_MODEL,
    api_key=settings.GROQ_API_KEY,
    temperature=0.2,
    max_tokens=1024,
)

skeptical_chain = _prompt | _llm | _parser


from app.core.logging import track_performance
from app.core.resilience import with_retry, with_timeout

@track_performance(task_name="skeptical_agent")
@with_retry(max_retries=3, base_delay=1.0, max_delay=5.0)
@with_timeout(seconds=20.0)
async def run_skeptical_agent(context: str, question: str) -> AgentOutput:
    """
    Invoke the Skeptical Agent asynchronously.

    Parameters
    ----------
    context  : Concatenated retrieved document chunks.
    question : User's original question string.

    Returns
    -------
    AgentOutput with agent_name='skeptical'.
    """
    logger.info("SkepticalAgent: invoking chain...")
    result = await skeptical_chain.ainvoke({"context": context, "question": question})
    logger.info("SkepticalAgent: completed. confidence=%.2f, signal=%s",
                result.confidence, result.agreement_signal)
    return result
