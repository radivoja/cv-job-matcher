# app/main.py — FastAPI application
from fastapi import FastAPI, UploadFile, File, HTTPException

from app.reader.extractor import extract_text_from_upload
from app.services.cv_parser import parse_cv
from app.services.job_parser import parse_job
from app.services.matcher import match
from app.models.match import MatchResult

import httpx
from fastapi import Form
from app.reader.web_reader import fetch_job_text

app = FastAPI(title="CV–Job Matcher")


@app.get("/health")
def health():
    #Simple liveness check
    return {"status": "ok"}


@app.post("/match", response_model=MatchResult)
async def match_endpoint(
    cv: UploadFile = File(...),
    job: UploadFile = File(...),
) -> MatchResult:
    #Match a CV against a job posting. Both files may be PDF or .txt
    try:
        cv_text = extract_text_from_upload(cv.filename, await cv.read())
        job_text = extract_text_from_upload(job.filename, await job.read())
    except (Exception, ValueError) as e:
        raise HTTPException(status_code=400, detail=str(e))

    cv_profile = parse_cv(cv_text)
    job_posting = parse_job(job_text)
    return match(cv_profile, job_posting)


# add alongside your other routes in app/main.py
@app.post("/match-url", response_model=MatchResult)
async def match_url_endpoint(
    cv: UploadFile = File(...),
    job_url: str = Form(...),
) -> MatchResult:
    #Match a CV file against a job posting fetched from a URL."""
    try:
        cv_text = extract_text_from_upload(cv.filename, await cv.read())
    except (Exception, ValueError) as e:
        raise HTTPException(status_code=400, detail=str(e))

    try:
        job_text = fetch_job_text(job_url)
    except httpx.HTTPError as e:
        raise HTTPException(status_code=502, detail=f"Could not fetch job page: {e}")
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    cv_profile = parse_cv(cv_text)
    job_posting = parse_job(job_text)
    return match(cv_profile, job_posting)
