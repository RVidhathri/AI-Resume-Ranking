from __future__ import annotations

from typing import List, Optional
from pydantic import BaseModel, Field


# ===============================
# Resume Upload
# ===============================
class UploadResumeResponse(BaseModel):
    resume_id: str
    skills: List[str] = Field(default_factory=list)
    years_experience: Optional[int] = None
    location: Optional[str] = None


# ===============================
# Matching Filters
# ===============================
class MatchFilters(BaseModel):
    skills: Optional[List[str]] = None
    min_years_experience: Optional[int] = None
    location: Optional[str] = None


# ===============================
# Match Request
# ===============================
class MatchRequest(BaseModel):
    job_description: str
    top_k: int = 10
    filters: Optional[MatchFilters] = None


# ===============================
# Match Result (single resume)
# ===============================
class MatchResult(BaseModel):
    resume_id: str
    similarity_score: float
    skills: Optional[List[str]] = None
    location: Optional[str] = None
    years_experience: Optional[int] = None
    filename: Optional[str] = None


# ===============================
# Match Response
# ===============================
class MatchResponse(BaseModel):
    results: List[MatchResult]
