from app.config import settings
from app.llm.client import client
from app.models.job import JobPosting
from app.prompts.job_extraction import JOB_EXTRACTION_SYSTEM_PROMPT

#Send raw job-posting text to OpenAI and return a validated JobPosting
async def parse_job(job_text: str) -> JobPosting:
    completion = await client.chat.completions.parse(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": JOB_EXTRACTION_SYSTEM_PROMPT},
            {"role": "user", "content": job_text},
        ],
        response_format=JobPosting,
        temperature=0,
    )
    return completion.choices[0].message.parsed