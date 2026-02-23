from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


class ResumeUploadResponse(BaseModel):
    resume_id: str
    filename: str
    status: str
    message: Optional[str] = None


class ResumeListItem(BaseModel):
    resume_id: str
    filename: str
    upload_time: str
    status: str
    skills: List[str] = []
    years_experience: Optional[int] = None
    location: Optional[str] = None
    file_size: int


class ResumeListResponse(BaseModel):
    resumes: List[ResumeListItem]
    total: int
    page: int
    per_page: int


class DuplicateResumeResponse(BaseModel):
    message: str = "Resume already exists"
    resume_id: str
    filename: str


class ErrorResponse(BaseModel):
    detail: str
    error_code: Optional[str] = None
