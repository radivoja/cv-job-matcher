import httpx
import pytest
from fastapi.testclient import TestClient
from openai import OpenAIError

import app.main as main
from app.models.cv import CVProfile
from app.models.job import JobPosting
from app.models.match import MatchResult

RESULT = MatchResult(
    match_percentage=80,
    justification="Good fit.",
    matched_skills=["Python"],
    missing_skills=["LangChain"],
)

CV_FILE = {"cv": ("cv.txt", b"Python developer", "text/plain")}
JOB_FILE = {"job": ("job.txt", b"Python and LangChain role", "text/plain")}


@pytest.fixture
def client(monkeypatch):
    async def fake_parse_cv(text):
        return CVProfile(skills=["Python"])

    async def fake_parse_job(text):
        return JobPosting(skills=["Python", "LangChain"])

    async def fake_match(cv, job):
        return RESULT

    monkeypatch.setattr(main, "parse_cv", fake_parse_cv)
    monkeypatch.setattr(main, "parse_job", fake_parse_job)
    monkeypatch.setattr(main, "match", fake_match)
    return TestClient(main.app)


def _raise(error):
    def raiser(*args, **kwargs):
        raise error

    return raiser


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "llm_configured" in data
    assert "model" in data


def test_match_returns_result(client):
    response = client.post("/match", files={**CV_FILE, **JOB_FILE})
    assert response.status_code == 200
    assert response.json() == RESULT.model_dump()


def test_match_rejects_unsupported_file_type(client):
    files = {"cv": ("cv.docx", b"data", "application/octet-stream"), **JOB_FILE}
    response = client.post("/match", files=files)
    assert response.status_code == 400
    assert "Unsupported file type" in response.json()["detail"]


def test_match_rejects_empty_file(client):
    files = {**CV_FILE, "job": ("job.txt", b"  ", "text/plain")}
    response = client.post("/match", files=files)
    assert response.status_code == 400


def test_match_requires_both_files(client):
    response = client.post("/match", files=CV_FILE)
    assert response.status_code == 422


def test_match_url_returns_result(client, monkeypatch):
    fetched = []
    monkeypatch.setattr(main, "fetch_job_text", lambda url: fetched.append(url) or "job text")

    response = client.post("/match-url", files=CV_FILE, data={"job_url": "https://example.com/job"})
    assert response.status_code == 200
    assert response.json() == RESULT.model_dump()
    assert fetched == ["https://example.com/job"]


def test_match_url_rejects_private_address(client):
    response = client.post("/match-url", files=CV_FILE, data={"job_url": "http://127.0.0.1:8000/health"})
    assert response.status_code == 422
    assert "public address" in response.json()["detail"]


def test_match_url_reports_fetch_failure(client, monkeypatch):
    monkeypatch.setattr(main, "fetch_job_text", _raise(httpx.ConnectError("connection refused")))

    response = client.post("/match-url", files=CV_FILE, data={"job_url": "https://example.com/job"})
    assert response.status_code == 502
    assert "Could not fetch job page" in response.json()["detail"]


def test_llm_failure_returns_502_without_leaking_details(client, monkeypatch):
    monkeypatch.setattr(main, "parse_cv", _raise(OpenAIError("Incorrect API key provided: sk-secret")))

    response = client.post("/match", files={**CV_FILE, **JOB_FILE})
    assert response.status_code == 502
    assert "sk-secret" not in response.text
