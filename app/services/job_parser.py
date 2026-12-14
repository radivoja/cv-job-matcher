from app.config import settings
from app.llm.client import client
from app.models.job import JobPosting
from app.prompts.job_extraction import JOB_EXTRACTION_SYSTEM_PROMPT
from app.services.cache import LRUCache

_cache = LRUCache()


async def parse_job(job_text: str) -> JobPosting:
    cached = _cache.get(job_text)
    if cached is not None:
        return cached

    completion = await client.chat.completions.parse(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": JOB_EXTRACTION_SYSTEM_PROMPT},
            {"role": "user", "content": job_text},
        ],
        response_format=JobPosting,
        temperature=0,
    )
    result = completion.choices[0].message.parsed
    _cache.put(job_text, result)
    return result