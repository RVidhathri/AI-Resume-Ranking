from __future__ import annotations

from functools import lru_cache
from typing import Any, Dict, List, Optional

from qdrant_client import QdrantClient
from qdrant_client.http.exceptions import UnexpectedResponse
from qdrant_client.http.models import (
    Distance,
    FieldCondition,
    Filter,
    HnswConfigDiff,
    MatchAny,
    MatchValue,
    PayloadSchemaType,
    Range,
    VectorParams,
)

from app.core.config import settings
from app.services.embedder import embed_text

# ============================================================
# Qdrant Client (Cloud-safe, REST-only)
# ============================================================
@lru_cache(maxsize=1)
def get_qdrant_client() -> QdrantClient:
    """Get cached Qdrant client"""
    try:
        client = QdrantClient(
            url=settings.QDRANT_URL,
            api_key=settings.QDRANT_API_KEY,
            timeout=30,
        )
        # Test connection
        client.get_collections()
        return client
    except Exception as e:
        print(f"Warning: Could not connect to Qdrant: {e}")
        print("Running in local mode without vector search...")
        return None


# ============================================================
# Collection setup
# ============================================================
def ensure_collection() -> None:
    client = get_qdrant_client()
    if not client:
        print("Skipping Qdrant collection setup - no client available")
        return

    collections = client.get_collections().collections
    existing = {c.name for c in collections}

    if settings.QDRANT_COLLECTION not in existing:
        client.create_collection(
            collection_name=settings.QDRANT_COLLECTION,
            vectors_config=VectorParams(
                size=settings.EMBEDDING_DIM,
                distance=Distance.COSINE,
                hnsw_config=HnswConfigDiff(
                    m=settings.HNSW_M,
                    ef_construct=settings.HNSW_EF_CONSTRUCT,
                ),
            ),
        )

    # Payload indexes (safe to re-run)
    indexes = {
        "sha256": PayloadSchemaType.KEYWORD,
        "location": PayloadSchemaType.KEYWORD,
        "years_experience": PayloadSchemaType.INTEGER,
        "skills": PayloadSchemaType.KEYWORD,
    }

    for field, schema in indexes.items():
        try:
            client.create_payload_index(
                collection_name=settings.QDRANT_COLLECTION,
                field_name=field,
                field_schema=schema,
            )
        except UnexpectedResponse:
            # Index already exists
            pass


# ============================================================
# Duplicate detection
# ============================================================
def find_by_sha256(sha256: str) -> Optional[dict]:
    client = get_qdrant_client()

    flt = Filter(
        must=[
            FieldCondition(
                key="sha256",
                match=MatchValue(value=sha256),
            )
        ]
    )

    points, _ = client.scroll(
        collection_name=settings.QDRANT_COLLECTION,
        scroll_filter=flt,
        limit=1,
        with_payload=True,
        with_vectors=False,
    )

    if not points:
        return None

    p = points[0]
    return {
        "point_id": str(p.id),
        "payload": p.payload or {},
    }


# ============================================================
# Insert / Update resume
# ============================================================
def upsert_resume(
    *,
    point_id: str,
    vector: List[float],
    payload: Dict[str, Any],
) -> None:
    client = get_qdrant_client()
    if not client:
        print("Warning: Vector storage not available - skipping upsert")
        return

    client.upsert(
        collection_name=settings.QDRANT_COLLECTION,
        points=[PointStruct(
            id=point_id,
            vector=vector,
            payload=payload,
        )],
    )


# ============================================================
# Search resumes
# ============================================================
def search_resumes(
    *,
    query_text: str,
    top_k: int,
    skills: Optional[List[str]] = None,
    min_years_experience: Optional[int] = None,
    location: Optional[str] = None,
) -> List[dict]:
    client = get_qdrant_client()
    if not client:
        print("Warning: Vector search not available - returning empty results")
        return []

    must: List[Any] = []

    if skills:
        must.append(
            FieldCondition(
                key="skills",
                match=MatchAny(any=[s.lower() for s in skills]),
            )
        )

    if location:
        must.append(
            FieldCondition(
                key="location",
                match=MatchValue(value=location.strip().lower()),
            )
        )

    if min_years_experience is not None:
        must.append(
            FieldCondition(
                key="years_experience",
                range=Range(gte=min_years_experience),
            )
        )

    flt = Filter(must=must) if must else None

    query_vector = embed_text(query_text)

    results = client.query_points(
        collection_name=settings.QDRANT_COLLECTION,
        query=query_vector,
        query_filter=flt,
        limit=top_k,
        with_payload=True,
        with_vectors=False,
    )

    return [
        {
            "resume_id": str(point.id),
            "score": float(point.score),
            "payload": point.payload or {},
        }
        for point in results.points
    ]
