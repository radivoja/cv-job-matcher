import logging
import time

from app.config import settings
from app.llm.client import client
from app.models.job import JobPosting
from app.prompts.job_extraction import JOB_EXTRACTION_SYSTEM_PROMPT
from app.services.cache import LRUCache

logger = logging.getLogger("app.job_parser")
_cache = LRUCache()


async def parse_job(job_text: str) -> JobPosting:
    cached = _cache.get(job_text)
    if cached is not None:
        logger.info("cache hit")
        return cached

    start = time.monotonic()
    completion = await client.chat.completions.parse(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": JOB_EXTRACTION_SYSTEM_PROMPT},
            {"role": "user", "content": job_text},
        ],
        response_format=JobPosting,
        temperature=0,
    )
    duration_ms = (time.monotonic() - start) * 1000
    logger.info("parsed in %.0fms", duration_ms)

    result = completion.choices[0].message.parsed
    _cache.put(job_text, result)
    return result