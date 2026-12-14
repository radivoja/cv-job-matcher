import logging
import time

from app.config import settings
from app.llm.client import client
from app.models.cv import CVProfile
from app.prompts.cv_extraction import CV_EXTRACTION_SYSTEM_PROMPT
from app.services.cache import LRUCache

logger = logging.getLogger("app.cv_parser")
_cache = LRUCache()


async def parse_cv(cv_text: str) -> CVProfile:
    cached = _cache.get(cv_text)
    if cached is not None:
        logger.info("cache hit")
        return cached

    start = time.monotonic()
    completion = await client.chat.completions.parse(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": CV_EXTRACTION_SYSTEM_PROMPT},
            {"role": "user", "content": cv_text},
        ],
        response_format=CVProfile,
        temperature=0,
    )
    duration_ms = (time.monotonic() - start) * 1000
    logger.info("parsed in %.0fms", duration_ms)

    result = completion.choices[0].message.parsed
    _cache.put(cv_text, result)
    return result