from types import SimpleNamespace

import pytest

from app.models.cv import CVProfile
from app.models.job import JobPosting
from app.models.match import MatchResult
from app.services import cv_parser, job_parser, matcher


class FakeClient:
    def __init__(self, parsed):
        self.calls = []
        self._parsed = parsed
        self.chat = SimpleNamespace(completions=SimpleNamespace(parse=self._parse))

    async def _parse(self, **kwargs):
        self.calls.append(kwargs)
        message = SimpleNamespace(parsed=self._parsed)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])


@pytest.mark.asyncio
async def test_parse_cv_sends_text_and_returns_profile(monkeypatch):
    profile = CVProfile(full_name="Emily Carter", skills=["Python"])
    fake = FakeClient(profile)
    monkeypatch.setattr(cv_parser, "client", fake)

    assert await cv_parser.parse_cv("raw cv text") is profile

    call = fake.calls[0]
    assert call["response_format"] is CVProfile
    assert call["temperature"] == 0
    assert call["messages"][-1] == {"role": "user", "content": "raw cv text"}


@pytest.mark.asyncio
async def test_parse_job_sends_text_and_returns_posting(monkeypatch):
    posting = JobPosting(job_title="LLM Engineer", skills=["Python"])
    fake = FakeClient(posting)
    monkeypatch.setattr(job_parser, "client", fake)

    assert await job_parser.parse_job("raw job text") is posting

    call = fake.calls[0]
    assert call["response_format"] is JobPosting
    assert call["temperature"] == 0
    assert call["messages"][-1] == {"role": "user", "content": "raw job text"}


@pytest.mark.asyncio
async def test_match_sends_both_documents_and_returns_result(monkeypatch):
    result = MatchResult(match_percentage=80, justification="Good fit.")
    fake = FakeClient(result)
    monkeypatch.setattr(matcher, "client", fake)

    cv = CVProfile(full_name="Emily Carter", skills=["pgvector"])
    job = JobPosting(job_title="LLM Engineer", skills=["vector databases"])
    assert await matcher.match(cv, job) is result

    call = fake.calls[0]
    assert call["response_format"] is MatchResult
    assert call["temperature"] == 0
    user_content = call["messages"][-1]["content"]
    assert "Emily Carter" in user_content
    assert "vector databases" in user_content
