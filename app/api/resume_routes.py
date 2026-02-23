from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
import os
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.resume import (
    DuplicateResumeResponse,
    ErrorResponse,
    ResumeListResponse,
    ResumeListItem,
    ResumeUploadResponse,
)
from app.services.resume_service import ResumeService, get_resume_service

router = APIRouter(prefix="/resumes", tags=["resumes"])


@router.post("/upload", response_model=ResumeUploadResponse)
async def upload_resume(
    file: UploadFile = File(...),
    location: Optional[str] = Form(None),
    years_experience: Optional[int] = Form(None),
    resume_service: ResumeService = Depends(get_resume_service),
) -> ResumeUploadResponse:
    """Upload a single resume"""
    try:
        print(f"Uploading file: {file.filename}, content_type: {file.content_type}")
        print(f"Location: {location}, Years experience: {years_experience}")
        
        result = await resume_service.upload_resume(
            file=file,
            location=location,
            years_experience=years_experience,
        )
        
        print(f"Upload result: {result}")
        
        if result["status"] == "duplicate":
            raise HTTPException(
                status_code=409,
                detail={
                    "message": "Resume already exists",
                    "resume_id": result["resume_id"],
                    "filename": result["filename"],
                }
            )
        
        return ResumeUploadResponse(
            resume_id=result["resume_id"],
            filename=result["filename"],
            status=result["status"],
            message="Resume uploaded successfully",
        )
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"Upload error: {str(e)}")
        print(f"Error type: {type(e)}")
        import traceback
        traceback.print_exc()
        
        raise HTTPException(
            status_code=400,
            detail={
                "message": f"Upload failed: {str(e)}",
                "error_code": "UPLOAD_ERROR"
            }
        )


@router.post("/upload-multiple", response_model=List[ResumeUploadResponse])
async def upload_multiple_resumes(
    files: List[UploadFile] = File(...),
    location: Optional[str] = Form(None),
    years_experience: Optional[int] = Form(None),
    resume_service: ResumeService = Depends(get_resume_service),
) -> List[ResumeUploadResponse]:
    """Upload multiple resumes"""
    results = []
    
    for file in files:
        try:
            result = await resume_service.upload_resume(
                file=file,
                location=location,
                years_experience=years_experience,
            )
            
            if result["status"] == "duplicate":
                results.append(
                    ResumeUploadResponse(
                        resume_id=result["resume_id"],
                        filename=result["filename"],
                        status="duplicate",
                        message="Resume already exists",
                    )
                )
            else:
                results.append(
                    ResumeUploadResponse(
                        resume_id=result["resume_id"],
                        filename=result["filename"],
                        status=result["status"],
                        message="Resume uploaded successfully",
                    )
                )
        
        except Exception as e:
            results.append(
                ResumeUploadResponse(
                    resume_id="",
                    filename=file.filename or "unknown",
                    status="failed",
                    message=f"Upload failed: {str(e)}",
                )
            )
    
    return results


@router.get("/", response_model=ResumeListResponse)
def list_resumes(
    page: int = 1,
    per_page: int = 20,
    status: Optional[str] = None,
    resume_service: ResumeService = Depends(get_resume_service),
) -> ResumeListResponse:
    """Get paginated list of resumes"""
    try:
        result = resume_service.get_resumes(
            page=page,
            per_page=per_page,
            status=status,
        )
        
        return ResumeListResponse(
            resumes=[
                ResumeListItem(**resume) for resume in result["resumes"]
            ],
            total=result["total"],
            page=result["page"],
            per_page=result["per_page"],
        )
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse(
                detail=f"Failed to list resumes: {str(e)}",
                error_code="LIST_ERROR",
            ).dict(),
        )


@router.get("/{resume_id}")
def get_resume(
    resume_id: str,
    resume_service: ResumeService = Depends(get_resume_service),
) -> dict:
    """Get a single resume by ID"""
    try:
        resume = resume_service.get_resume_by_id(resume_id)
        if not resume:
            raise HTTPException(
                status_code=404,
                detail=ErrorResponse(
                    detail="Resume not found",
                    error_code="NOT_FOUND",
                ).dict(),
            )
        
        return {
            "resume_id": resume.resume_id,
            "filename": resume.filename,
            "upload_time": resume.created_at.isoformat(),
            "status": resume.status,
            "skills": resume.skills,
            "years_experience": resume.years_experience,
            "location": resume.location,
            "file_size": resume.file_size,
            "error_message": resume.error_message,
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse(
                detail=f"Failed to get resume: {str(e)}",
                error_code="GET_ERROR",
            ).dict(),
        )


@router.get("/{resume_id}/download")
def download_resume(
    resume_id: str,
    resume_service: ResumeService = Depends(get_resume_service),
) -> FileResponse:
    """Download the actual resume file"""
    try:
        resume = resume_service.get_resume_by_id(resume_id)
        if not resume:
            raise HTTPException(
                status_code=404,
                detail=ErrorResponse(
                    detail="Resume not found",
                    error_code="NOT_FOUND",
                ).dict(),
            )
        
        # Get the file path from the resume service
        file_path = resume_service.get_resume_file_path(resume_id)
        if not file_path or not os.path.exists(file_path):
            raise HTTPException(
                status_code=404,
                detail=ErrorResponse(
                    detail="Resume file not found",
                    error_code="FILE_NOT_FOUND",
                ).dict(),
            )
        
        # Determine media type based on file extension
        filename = resume.filename
        if filename.lower().endswith('.pdf'):
            media_type = 'application/pdf'
        elif filename.lower().endswith('.docx'):
            media_type = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
        else:
            media_type = 'text/plain'
        
        return FileResponse(
            path=file_path,
            filename=filename,
            media_type=media_type,
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse(
                detail=f"Failed to download resume: {str(e)}",
                error_code="DOWNLOAD_ERROR",
            ).dict(),
        )
