# app/main.py — FastAPI application
import asyncio

import httpx
from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from openai import OpenAIError
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.models.common import ErrorResponse
from app.reader.extractor import extract_text_from_upload
from app.reader.web_reader import fetch_job_text
from app.services.cv_parser import parse_cv
from app.services.job_parser import parse_job
from app.services.matcher import match
from app.models.match import MatchResult

limiter = Limiter(key_func=get_remote_address)
app = FastAPI(title="CV–Job Matcher")
app.state.limiter = limiter


def _error(status: int, error: str, detail: str) -> JSONResponse:
    return JSONResponse(status_code=status, content=ErrorResponse(error=error, detail=detail).model_dump())


@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    return _error(429, "rate_limited", "Too many requests. Try again later.")


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    messages = "; ".join(f"{'.'.join(str(l) for l in e['loc'])}: {e['msg']}" for e in exc.errors())
    return _error(422, "validation_error", messages)


@app.exception_handler(OpenAIError)
async def openai_error_handler(request: Request, exc: OpenAIError) -> JSONResponse:
    return _error(502, "llm_error", f"LLM request failed ({type(exc).__name__}).")


@app.get("/health")
def health():
    #Simple liveness check
    return {"status": "ok"}


@app.post("/match", response_model=MatchResult)
@limiter.limit("10/minute")
async def match_endpoint(
    request: Request,
    cv: UploadFile = File(...),
    job: UploadFile = File(...),
) -> MatchResult:
    #Match a CV against a job posting. Both files may be PDF or .txt
    try:
        cv_text = extract_text_from_upload(cv.filename, await cv.read())
        job_text = extract_text_from_upload(job.filename, await job.read())
    except (Exception, ValueError) as e:
        return _error(400, "bad_input", str(e))

    cv_profile, job_posting = await asyncio.gather(
        parse_cv(cv_text), parse_job(job_text),
    )
    return await match(cv_profile, job_posting)


@app.post("/match-url", response_model=MatchResult)
@limiter.limit("10/minute")
async def match_url_endpoint(
    request: Request,
    cv: UploadFile = File(...),
    job_url: str = Form(...),
) -> MatchResult:
    #Match a CV file against a job posting fetched from a URL
    try:
        cv_text = extract_text_from_upload(cv.filename, await cv.read())
    except (Exception, ValueError) as e:
        return _error(400, "bad_input", str(e))

    try:
        job_text = fetch_job_text(job_url)
    except httpx.HTTPError as e:
        return _error(502, "fetch_error", f"Could not fetch job page: {e}")
    except ValueError as e:
        return _error(422, "invalid_url", str(e))

    cv_profile, job_posting = await asyncio.gather(
        parse_cv(cv_text), parse_job(job_text),
    )
    return await match(cv_profile, job_posting)
