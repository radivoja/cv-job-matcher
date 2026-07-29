# app/models/match.py
from pydantic import BaseModel, Field


class MatchResult(BaseModel):
    match_percentage: int = Field(..., ge=0, le=100, description="Overall match score, 0 to 100.")
    justification: str = Field(..., description="Short explanation of the score.")
    matched_skills: list[str] = Field(default_factory=list, description="Job skills the candidate has.")
    missing_skills: list[str] = Field(default_factory=list, description="Job skills the candidate lacks.")