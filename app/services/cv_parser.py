from app.config import settings
from app.llm.client import client
from app.models.cv import CVProfile
from app.prompts.cv_extraction import CV_EXTRACTION_SYSTEM_PROMPT

#Send raw CV text to OpenAI and return a validated CVProfile
async def parse_cv(cv_text: str) -> CVProfile:
    completion = await client.chat.completions.parse(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": CV_EXTRACTION_SYSTEM_PROMPT},
            {"role": "user", "content": cv_text},
        ],
        response_format=CVProfile,
        temperature=0,
    )
    return completion.choices[0].message.parsed