from typing import Any, Dict, List, Optional

from app.services.embedder import embed_text
from app.services.qdrant_store import search_resumes


def match_resumes(
    *,
    jd_text: str,
    top_k: int = 5,
    skills: Optional[List[str]] = None,
    location: Optional[str] = None,
    min_years_experience: Optional[int] = None,
) -> List[Dict[str, Any]]:
    # 1️⃣ Embed JD
    jd_vector = embed_text(jd_text)

    # 2️⃣ Vector search
    results = search_resumes(
        query_vector=jd_vector,
        top_k=top_k,
        skills=skills,
        location=location,
        min_years_experience=min_years_experience,
    )

    # 3️⃣ Format response
    return [
        {
            "resume_id": r["resume_id"],
            "score": round(r["score"], 4),
            "skills": r["payload"].get("skills"),
            "location": r["payload"].get("location"),
            "years_experience": r["payload"].get("years_experience"),
            "filename": r["payload"].get("filename"),
        }
        for r in results
    ]
