from __future__ import annotations

import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import HTTPException, UploadFile, Depends
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.database import get_db
from app.models.resume import Resume
from app.services.embedder import embed_text
from app.services.metadata import extract_location, extract_skills, extract_years_experience
from app.services.qdrant_store import find_by_sha256, upsert_resume
from app.services.text_extract import extract_text
from app.utils.files import write_bytes_secure
from app.utils.hashing import sha256_bytes


def get_resume_service(db: Session = Depends(get_db)) -> ResumeService:
    return ResumeService(db)


class ResumeService:
    def __init__(self, db: Session):
        self.db = db

    async def upload_resume(
        self,
        file: UploadFile,
        location: Optional[str] = None,
        years_experience: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Upload and process a single resume"""
        
        print(f"=== Resume Upload Started ===")
        print(f"Filename: {file.filename}")
        print(f"Content-Type: {file.content_type}")
        print(f"Location: {location}")
        print(f"Years Experience: {years_experience}")
        
        # Validate file
        if not file.filename:
            print("ERROR: Missing filename")
            raise HTTPException(status_code=400, detail="Missing filename")

        if not file.filename.strip():
            print("ERROR: Empty filename")
            raise HTTPException(status_code=400, detail="Empty filename")

        ext = Path(file.filename).suffix.lower()
        print(f"File extension: {ext}")
        if ext not in {".pdf", ".docx", ".txt"}:
            print(f"ERROR: Unsupported file type: {ext}")
            raise HTTPException(
                status_code=400, 
                detail=f"Unsupported file type: {ext}. Supported: PDF, DOCX, TXT"
            )

        # Read file content
        try:
            print("Reading file content...")
            raw = await file.read()
            print(f"File size: {len(raw)} bytes")
            
            if len(raw) == 0:
                print("ERROR: Empty file")
                raise HTTPException(status_code=400, detail="File is empty")
                
        except Exception as e:
            print(f"ERROR: Failed to read file: {str(e)}")
            import traceback
            traceback.print_exc()
            raise HTTPException(status_code=500, detail=f"Failed to read file: {str(e)}")

        # Reset file position for potential re-reading
        try:
            await file.seek(0)
        except Exception as e:
            print(f"WARNING: Could not reset file position: {str(e)}")

        # Check file size
        max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
        print(f"Max file size: {max_bytes} bytes")
        if len(raw) > max_bytes:
            print(f"ERROR: File too large: {len(raw)} > {max_bytes}")
            raise HTTPException(
                status_code=413, 
                detail=f"File too large. Max size: {settings.MAX_UPLOAD_SIZE_MB}MB"
            )

        # Calculate hash for duplicate detection
        file_hash = sha256_bytes(raw)
        print(f"File hash: {file_hash}")
        
        # Check for duplicates in database
        print("Checking for duplicates in database...")
        existing = self.db.query(Resume).filter(Resume.file_hash == file_hash).first()
        if existing:
            print(f"Duplicate found in database: {existing.resume_id} - {existing.filename}")
            return {
                "resume_id": existing.resume_id,
                "filename": existing.filename,
                "status": "duplicate",
                "message": "Resume already exists",
            }

        # Check for duplicates in Qdrant (legacy data)
        print("Checking for duplicates in Qdrant...")
        qdrant_duplicate = find_by_sha256(file_hash)
        if qdrant_duplicate:
            print(f"Duplicate found in Qdrant: {qdrant_duplicate['point_id']}")
            # Create DB record for existing Qdrant data
            resume_record = Resume(
                resume_id=qdrant_duplicate["point_id"],
                filename=file.filename,
                file_hash=file_hash,
                file_path="",  # No file stored for legacy data
                content_type=file.content_type or "application/octet-stream",
                file_size=len(raw),
                status="duplicate",
            )
            self.db.add(resume_record)
            self.db.commit()
            
            return {
                "resume_id": qdrant_duplicate["point_id"],
                "filename": file.filename,
                "status": "duplicate",
                "message": "Resume already exists",
            }

        print("No duplicates found, proceeding with upload...")

        try:
            # Extract text
            try:
                print("Extracting text from file...")
                text = extract_text(file.filename, raw)
                print(f"Text extracted successfully: {len(text)} characters")
                if len(text) > 200:
                    print(f"First 200 chars: {text[:200]}...")
                else:
                    print(f"Full text: {text}")
            except Exception as e:
                print(f"ERROR: Text extraction failed: {str(e)}")
                import traceback
                traceback.print_exc()
                raise HTTPException(
                    status_code=400, 
                    detail=f"Failed to extract text from {ext} file: {str(e)}"
                )

            if not text.strip():
                print("ERROR: No text extracted from file")
                raise HTTPException(
                    status_code=400, 
                    detail="Could not extract any text from the file"
                )

            # Generate embedding
            try:
                print("Generating embedding...")
                vector = embed_text(text)
                print(f"Embedding generated successfully: {len(vector)} dimensions")
            except Exception as e:
                print(f"ERROR: Embedding generation failed: {str(e)}")
                import traceback
                traceback.print_exc()
                raise HTTPException(
                    status_code=500, 
                    detail=f"Failed to generate embedding: {str(e)}"
                )

            # Extract metadata
            skills = extract_skills(text)
            exp_years = years_experience or extract_years_experience(text)
            loc = location or extract_location(text)

            # Store file securely
            storage_dir = Path(settings.RESUME_STORAGE_DIR)
            storage_dir.mkdir(parents=True, exist_ok=True)
            storage_path = storage_dir / f"{file_hash}{ext}"
            write_bytes_secure(storage_path, raw)

            # Create database record
            resume_id = str(uuid.uuid4())
            resume_record = Resume(
                resume_id=resume_id,
                filename=file.filename,
                file_hash=file_hash,
                file_path=str(storage_path),
                content_type=file.content_type or "application/octet-stream",
                file_size=len(raw),
                status="processed",
                skills=json.dumps(skills),
                years_experience=exp_years,
                location=loc.lower() if loc else None,
                processed_at=datetime.utcnow(),
            )
            self.db.add(resume_record)
            self.db.commit()
            self.db.refresh(resume_record)

            # Store in Qdrant
            payload = {
                "resume_id": resume_id,
                "skills": [s.lower() for s in skills],
                "years_experience": exp_years or 0,
                "location": loc.lower() if loc else None,
                "filename": file.filename,
            }
            
            upsert_resume(
                point_id=resume_id,
                vector=vector,
                payload=payload,
            )

            return {
                "resume_id": resume_id,
                "filename": file.filename,
                "status": "success",
                "skills": skills,
                "years_experience": exp_years,
                "location": loc,
            }

        except HTTPException:
            # Re-raise HTTP exceptions
            raise
        except Exception as e:
            # Log error and update database
            error_msg = f"Processing failed: {str(e)}"
            
            # Try to create error record
            try:
                resume_record = Resume(
                    resume_id=str(uuid.uuid4()),
                    filename=file.filename,
                    file_hash=file_hash,
                    file_path="",
                    content_type=file.content_type or "application/octet-stream",
                    file_size=len(raw),
                    status="failed",
                    error_message=error_msg,
                )
                self.db.add(resume_record)
                self.db.commit()
            except:
                pass  # If even this fails, just return error
            
            raise HTTPException(status_code=500, detail=error_msg)

    def get_resumes(
        self,
        page: int = 1,
        per_page: int = 20,
        status: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Get paginated list of resumes"""
        
        query = self.db.query(Resume)
        
        if status:
            query = query.filter(Resume.status == status)
        
        total = query.count()
        
        # Apply pagination
        offset = (page - 1) * per_page
        resumes = query.offset(offset).limit(per_page).all()
        
        # Convert to response format
        resume_list = []
        for resume in resumes:
            skills = []
            if resume.skills:
                try:
                    skills = json.loads(resume.skills)
                except:
                    skills = []
            
            resume_list.append({
                "resume_id": resume.resume_id,
                "filename": resume.filename,
                "upload_time": resume.created_at.isoformat(),
                "status": resume.status,
                "skills": skills,
                "years_experience": resume.years_experience,
                "location": resume.location,
                "file_size": resume.file_size,
            })
        
        return {
            "resumes": resume_list,
            "total": total,
            "page": page,
            "per_page": per_page,
        }

    def get_resume_by_id(self, resume_id: str) -> Optional[Resume]:
        """Get a single resume by ID"""
        return self.db.query(Resume).filter(Resume.resume_id == resume_id).first()
    
    def get_resume_file_path(self, resume_id: str) -> Optional[str]:
        """Get file path for a resume by ID"""
        resume = self.get_resume_by_id(resume_id)
        if not resume:
            return None
        
        # Use the file_hash field from database
        sha256_hash = resume.file_hash
        
        # Find file in storage directory
        storage_dir = Path(settings.RESUME_STORAGE_DIR)
        if not storage_dir.exists():
            return None
        
        # Look for files with hash as prefix
        for file_path in storage_dir.glob(f"{sha256_hash}*"):
            if file_path.is_file():
                return str(file_path)
        
        return None


def get_resume_service(db: Session = Depends(get_db)) -> ResumeService:
    """Dependency to get resume service"""
    return ResumeService(db)
