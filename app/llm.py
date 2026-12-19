import logging

from dotenv import load_dotenv
from pydantic_ai import Agent, Tool
from pydantic_ai.models.openai import OpenAIResponsesModelSettings

from app.deps import AppDeps
from app.models import AgentResponse
from core.config import MODEL, REASONING_EFFORT, SYSTEM_PROMPT
from db_ops.retrieval import get_chunks_with_definitions

logger = logging.getLogger(__name__)
load_dotenv()


agent = Agent(
    MODEL,
    instructions=SYSTEM_PROMPT,
    output_type=AgentResponse,
    tools=[Tool(get_chunks_with_definitions, sequential=True)],
    deps_type=AppDeps,
    model_settings=OpenAIResponsesModelSettings(
        openai_reasoning_summary="concise", openai_reasoning_effort=REASONING_EFFORT
    ),
)
logger.info("agent initialised with model name: %s", MODEL)
