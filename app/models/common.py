# app/models/common.py
from enum import Enum

from pydantic import BaseModel


class Seniority(str, Enum):
    JUNIOR = "junior"
    MID = "mid"
    SENIOR = "senior"
    LEAD = "lead"
    UNKNOWN = "unknown"


class ErrorResponse(BaseModel):
    error: str
    detail: str