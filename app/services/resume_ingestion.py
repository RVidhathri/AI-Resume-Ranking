from __future__ import annotations

import os
import uuid
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import HTTPException, UploadFile
from pydantic import BaseModel

from app.core.config import settings
from app.services.embedder import embed_text
from app.services.metadata import (
    extract_location,
    extract_skills,
    extract_years_experience,
)
from app.services.qdrant_store import find_by_sha256, upsert_resume
from app.services.text_extract import extract_text
from app.utils.files import write_bytes_secure
from app.utils.hashing import sha256_bytes


def _validate_upload(file: UploadFile) -> None:
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing filename")

    ext = Path(file.filename).suffix.lower()
    if ext not in {".pdf", ".docx", ".txt"}:
        raise HTTPException(status_code=400, detail="Unsupported file type")


async def ingest_resume(
    *,
    file: UploadFile,
    location_override: Optional[str] = None,
    years_experience_override: Optional[int] = None,
) -> Dict[str, Any]:
    _validate_upload(file)

    raw = await file.read()

    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(raw) > max_bytes:
        raise HTTPException(status_code=413, detail="File too large")

    # ---------- Dedup ----------
    sha256 = sha256_bytes(raw)
    existing = find_by_sha256(sha256)
    if existing:
        raise HTTPException(
            status_code=409,
            detail={
                "message": "Duplicate resume",
                "resume_id": existing["point_id"],
            },
        )

    # ---------- Text extraction ----------
    try:
        text = extract_text(file.filename, raw)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if not text.strip():
        raise HTTPException(status_code=400, detail="Could not extract text")

    # ---------- Embedding ----------
    vec = embed_text(text)

    # ---------- Metadata ----------
    skills = extract_skills(text)
    years_experience = (
        years_experience_override
        if years_experience_override is not None
        else extract_years_experience(text)
    )
    location = location_override or extract_location(text)
    location = location.strip().lower() if location else None

    # ---------- Storage ----------
    ext = Path(file.filename).suffix.lower()
    storage_dir = Path(settings.RESUME_STORAGE_DIR)
    storage_dir.mkdir(parents=True, exist_ok=True)

    storage_path = storage_dir / f"{sha256}{ext}"
    write_bytes_secure(storage_path, raw)

    # ---------- Payload ----------
    payload: Dict[str, Any] = {
        "sha256": sha256,
        "filename": os.path.basename(file.filename),
        "storage_path": str(storage_path),
        "skills": skills or [],
        "years_experience": years_experience or 0,
        "location": location or "unknown",
    }

    # ---------- Qdrant ----------
    upsert_resume(
        point_id=str(uuid.UUID(sha256[0:32])),  # Convert first 32 hex chars to UUID
        vector=vec,
        payload=payload,
    )

    return {
        "resume_id": sha256,
        "skills": payload["skills"],
        "years_experience": payload["years_experience"],
        "location": payload["location"],
    }
