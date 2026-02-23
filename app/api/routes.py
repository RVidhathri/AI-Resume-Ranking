from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, File, Form, UploadFile

from app.api.schemas import (
    MatchRequest,
    MatchResponse,
    MatchResult,
    UploadResumeResponse,
)
from app.services.metadata import extract_skills
from app.services.qdrant_store import search_resumes
from app.services.resume_ingestion import ingest_resume

router = APIRouter()


# ======================================================
# Upload Resume
# ======================================================
@router.post("/upload-resume", response_model=UploadResumeResponse)
async def upload_resume(
    file: UploadFile = File(...),
    location: Optional[str] = Form(default=None),
    years_experience: Optional[int] = Form(default=None),
) -> UploadResumeResponse:
    res = await ingest_resume(
        file=file,
        location_override=location,
        years_experience_override=years_experience,
    )
    return UploadResumeResponse(**res)


# ======================================================
# Match Resumes
# ======================================================
@router.post("/match-resumes", response_model=MatchResponse)
def match_resumes(req: MatchRequest) -> MatchResponse:
    jd = req.job_description.strip()
    if not jd:
        return MatchResponse(results=[])

    jd_skills = set(extract_skills(jd))

    flt = req.filters
    hits = search_resumes(
        query_text=jd,
        top_k=req.top_k,
        skills=flt.skills if flt else None,
        min_years_experience=flt.min_years_experience if flt else None,
        location=flt.location if flt else None,
    )

    results: List[MatchResult] = []

    for h in hits:
        payload = h.get("payload", {})

        resume_skills = set(payload.get("skills") or [])
        matched = sorted(
            jd_skills.intersection({s.lower() for s in resume_skills})
        )

        results.append(
            MatchResult(
                resume_id=h["resume_id"],
                similarity_score=h["score"],
                skills=payload.get("skills"),
                location=payload.get("location"),
                years_experience=payload.get("years_experience"),
                filename=payload.get("filename"),
            )
        )

    results.sort(key=lambda r: r.similarity_score, reverse=True)
    return MatchResponse(results=results)
