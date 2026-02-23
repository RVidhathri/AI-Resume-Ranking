from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


class MatchFilters(BaseModel):
    skills: Optional[List[str]] = None
    min_years_experience: Optional[int] = None
    location: Optional[str] = None


class MatchRequest(BaseModel):
    job_description: str = Field(..., min_length=1, description="Job description to search for")
    top_k: int = Field(3, ge=1, le=10, description="Number of results to return")
    filters: Optional[MatchFilters] = None


class SearchResult(BaseModel):
    resume_id: str
    similarity_score: float = Field(..., ge=0.0, le=1.0, description="Similarity score (0-1)")
    filename: str
    skills: List[str] = []
    location: Optional[str] = None
    years_experience: Optional[int] = None
    upload_time: str
    status: str


class MatchResponse(BaseModel):
    results: List[SearchResult]
    total_found: Optional[int] = None
