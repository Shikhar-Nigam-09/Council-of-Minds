"""
agents/logical_agent.py
------------------------
Logical Agent: clinical evidence-based reasoning using llama-3.1-8b-instant via Groq.
"""
import json
import logging
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
from langchain_core.output_parsers import PydanticOutputParser

from app.core.config import settings
from app.agents.base import AgentOutput
from app.prompts.logical_prompt import LOGICAL_SYSTEM_PROMPT, LOGICAL_HUMAN_TEMPLATE
from app.core.logging import track_performance
from app.core.resilience import with_retry, with_timeout
logger = logging.getLogger("council_of_minds.agents.logical")

_parser = PydanticOutputParser(pydantic_object=AgentOutput)

_prompt = ChatPromptTemplate.from_messages([
    ("system", LOGICAL_SYSTEM_PROMPT),
    ("human", LOGICAL_HUMAN_TEMPLATE),
])

_llm = ChatGroq(
    model=settings.AGENT_MODEL,
    api_key=settings.GROQ_API_KEY,
    temperature=0.2,
    max_tokens=1024,
)

# LangChain LCEL chain: prompt | llm | parser
logical_chain = _prompt | _llm | _parser


@track_performance(task_name="logical_agent")
@with_retry(max_retries=3, base_delay=1.0, max_delay=5.0)
@with_timeout(seconds=20.0)
async def run_logical_agent(context: str, question: str) -> AgentOutput:
    """
    Invoke the Logical Agent asynchronously.

    Parameters
    ----------
    context  : Concatenated retrieved document chunks.
    question : User's original question string.

    Returns
    -------
    AgentOutput with agent_name='logical'.
    """
    logger.info("LogicalAgent: invoking chain...")
    result = await logical_chain.ainvoke({"context": context, "question": question})
    logger.info("LogicalAgent: completed. confidence=%.2f, signal=%s",
                result.confidence, result.agreement_signal)
    return result
