import pytest
from pydantic import ValidationError

from app.models.common import Seniority
from app.models.cv import CVProfile
from app.models.job import JobPosting
from app.models.match import MatchResult


@pytest.mark.parametrize("score", [-1, 101, 150])
def test_match_percentage_out_of_range_is_rejected(score):
    with pytest.raises(ValidationError):
        MatchResult(match_percentage=score, justification="out of range")


def test_match_result_skill_lists_default_to_empty():
    result = MatchResult(match_percentage=50, justification="ok")
    assert result.matched_skills == []
    assert result.missing_skills == []


def test_empty_profiles_default_to_unknown_seniority():
    assert CVProfile().seniority is Seniority.UNKNOWN
    assert JobPosting().seniority is Seniority.UNKNOWN
