# app/models/job.py
from typing import Optional
from pydantic import BaseModel, Field

from app.models.common import Seniority


class EducationRequirement(BaseModel):
    degree: Optional[str] = Field(None, description="Required degree, e.g. 'BSc'.")
    field_of_study: Optional[str] = Field(None, description="Required field, e.g. 'Computer Science'.")


class JobPosting(BaseModel):
    job_title: Optional[str] = Field(None, description="Title of the role.")
    company: Optional[str] = Field(None, description="Hiring company.")
    seniority: Seniority = Field(Seniority.UNKNOWN, description="Required seniority for the role.")
    min_years_experience: Optional[float] = Field(None, description="Minimum years of experience required.")
    skills: list[str] = Field(default_factory=list, description="All skills the role asks for (all equally required).")
    responsibilities: list[str] = Field(default_factory=list, description="Key duties of the role.")
    education_requirements: list[EducationRequirement] = Field(default_factory=list)
    languages_required: list[str] = Field(default_factory=list)