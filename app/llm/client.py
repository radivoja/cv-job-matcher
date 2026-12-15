from openai import AsyncOpenAI

from app.config import settings

client = AsyncOpenAI(
    api_key=settings.openai_api_key,
    timeout=settings.llm_timeout,
    max_retries=settings.llm_max_retries,
)