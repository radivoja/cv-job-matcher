# app/services/matcher.py
import logging
import time

from app.config import settings
from app.llm.client import client
from app.models.cv import CVProfile
from app.models.job import JobPosting
from app.models.match import MatchResult
from app.prompts.matching import MATCHING_SYSTEM_PROMPT
from app.services.cache import LRUCache

logger = logging.getLogger("app.matcher")
_cache = LRUCache()


async def match(cv: CVProfile, job: JobPosting) -> MatchResult:
    user_content = (
        f"CANDIDATE CV (JSON):\n{cv.model_dump_json(indent=2)}\n\n"
        f"JOB POSTING (JSON):\n{job.model_dump_json(indent=2)}"
    )

    cached = _cache.get(user_content)
    if cached is not None:
        logger.info("cache hit")
        return cached

    start = time.monotonic()
    completion = await client.chat.completions.parse(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": MATCHING_SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ],
        response_format=MatchResult,
        temperature=0,
    )
    duration_ms = (time.monotonic() - start) * 1000
    logger.info("matched in %.0fms", duration_ms)

    result = completion.choices[0].message.parsed
    _cache.put(user_content, result)
    return result