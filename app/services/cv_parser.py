from app.config import settings
from app.llm.client import client
from app.models.cv import CVProfile
from app.prompts.cv_extraction import CV_EXTRACTION_SYSTEM_PROMPT
from app.services.cache import LRUCache

_cache = LRUCache()


async def parse_cv(cv_text: str) -> CVProfile:
    cached = _cache.get(cv_text)
    if cached is not None:
        return cached

    completion = await client.chat.completions.parse(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": CV_EXTRACTION_SYSTEM_PROMPT},
            {"role": "user", "content": cv_text},
        ],
        response_format=CVProfile,
        temperature=0,
    )
    result = completion.choices[0].message.parsed
    _cache.put(cv_text, result)
    return result