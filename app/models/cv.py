# app/models/cv.py
from typing import Optional
from pydantic import BaseModel, Field

from app.models.common import Seniority


class WorkExperience(BaseModel):
    title: Optional[str] = Field(None, description="Job title, e.g. 'Backend Developer'.")
    company: Optional[str] = Field(None, description="Employer name.")
    start_date: Optional[str] = Field(None, description="Start date as written, e.g. 'Jan 2020'.")
    end_date: Optional[str] = Field(None, description="End date as written, e.g. 'Present'.")
    description: Optional[str] = Field(None, description="Short summary of the role.")
    skills_used: list[str] = Field(default_factory=list, description="Technologies used in this role.")


class Education(BaseModel):
    degree: Optional[str] = Field(None, description="Degree, e.g. 'BSc', 'MSc'.")
    field_of_study: Optional[str] = Field(None, description="Field, e.g. 'Computer Science'.")
    institution: Optional[str] = Field(None, description="School or university.")
    year: Optional[str] = Field(None, description="Graduation year as written, e.g. '2018'.")


class CVProfile(BaseModel):
    full_name: Optional[str] = Field(None, description="Candidate's full name.")
    headline: Optional[str] = Field(None, description="Headline, e.g. 'Senior Java Developer'.")
    total_years_experience: Optional[float] = Field(None, description="Estimated total years of experience.")
    seniority: Seniority = Field(Seniority.UNKNOWN, description="Overall seniority inferred from the CV.")
    skills: list[str] = Field(default_factory=list, description="Flat list of skills / technologies.")
    work_experience: list[WorkExperience] = Field(default_factory=list)
    education: list[Education] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list, description="Spoken languages, e.g. 'English'.")