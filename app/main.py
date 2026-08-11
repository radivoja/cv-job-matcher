# app/main.py — FastAPI application
from fastapi import FastAPI, UploadFile, File, HTTPException

from app.reader.extractor import extract_text_from_upload
from app.services.cv_parser import parse_cv
from app.services.job_parser import parse_job
from app.services.matcher import match
from app.models.match import MatchResult

app = FastAPI(title="CV–Job Matcher")


@app.get("/health")
def health():
    """Simple liveness check."""
    return {"status": "ok"}


@app.post("/match", response_model=MatchResult)
async def match_endpoint(
    cv: UploadFile = File(...),
    job: UploadFile = File(...),
) -> MatchResult:
    """Match a CV against a job posting. Both files may be PDF or .txt."""
    try:
        cv_text = extract_text_from_upload(cv.filename, await cv.read())
        job_text = extract_text_from_upload(job.filename, await job.read())
    except (UnsupportedFileType, ValueError) as e:
        raise HTTPException(status_code=400, detail=str(e))

    cv_profile = parse_cv(cv_text)
    job_posting = parse_job(job_text)
    return match(cv_profile, job_posting)