from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException

from app.schemas.resume import ErrorResponse
from app.schemas.search import (
    MatchRequest,
    MatchResponse,
    SearchResult,
)
from app.services.resume_service import ResumeService, get_resume_service
from app.services.qdrant_store import search_resumes

router = APIRouter(prefix="/search", tags=["search"])


@router.post("/semantic", response_model=MatchResponse)
async def semantic_search(
    request: MatchRequest,
    resume_service: ResumeService = Depends(get_resume_service),
) -> MatchResponse:
    """Perform semantic search on resumes"""
    try:
        # Validate job description
        if not request.job_description.strip():
            raise HTTPException(
                status_code=400,
                detail=ErrorResponse(
                    detail="Job description cannot be empty",
                    error_code="EMPTY_JD",
                ).dict(),
            )
        
        # Perform vector search
        hits = search_resumes(
            query_text=request.job_description,
            top_k=request.top_k,
            skills=request.filters.skills if request.filters else None,
            min_years_experience=request.filters.min_years_experience if request.filters else None,
            location=request.filters.location if request.filters else None,
        )
        
        # Convert to response format
        results: List[SearchResult] = []
        for hit in hits:
            payload = hit.get("payload", {})
            
            # Get additional info from database
            resume_record = resume_service.get_resume_by_id(hit["resume_id"])
            
            result = SearchResult(
                resume_id=hit["resume_id"],
                similarity_score=hit["score"],
                filename=payload.get("filename", "Unknown"),
                skills=payload.get("skills", []),
                location=payload.get("location"),
                years_experience=payload.get("years_experience", 0),
                upload_time=resume_record.created_at.isoformat() if resume_record else "",
                status=resume_record.status if resume_record else "unknown",
            )
            results.append(result)
        
        return MatchResponse(results=results)
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse(
                detail=f"Search failed: {str(e)}",
                error_code="SEARCH_ERROR",
            ).dict(),
        )
