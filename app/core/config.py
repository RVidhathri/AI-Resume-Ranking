from __future__ import annotations

from functools import lru_cache
from typing import List, Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # ✅ This makes FastAPI read values from .env automatically
    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )

    # --------------------------------------------------
    # App
    # --------------------------------------------------
    APP_NAME: str = "AI Resume Matching System"

    # --------------------------------------------------
    # Qdrant
    # --------------------------------------------------
    QDRANT_URL: str
    QDRANT_API_KEY: Optional[str] = None
    QDRANT_COLLECTION: str = "resumes"

    # --------------------------------------------------
    # Embeddings
    # --------------------------------------------------
    EMBEDDING_PROVIDER: str = "gemini"  # local | gemini
    EMBEDDING_DIM: int = 768

    EMBEDDING_MODEL_LOCAL: str = "BAAI/bge-small-en-v1.5"
    EMBEDDING_MODEL_GEMINI: str = "text-embedding-004"

    GEMINI_API_KEY: Optional[str] = None

    # --------------------------------------------------
    # Vector search tuning
    # --------------------------------------------------
    HNSW_M: int = 16
    HNSW_EF_CONSTRUCT: int = 128
    SEARCH_HNSW_EF: int = 64

    # --------------------------------------------------
    # Resume handling
    # --------------------------------------------------
    RESUME_STORAGE_DIR: str = "data/resumes"
    MAX_UPLOAD_SIZE_MB: int = 10

    # --------------------------------------------------
    # Skill extraction keywords
    # --------------------------------------------------
    SKILL_KEYWORDS: List[str] = Field(
        default_factory=lambda: [
            "python",
            "java",
            "javascript",
            "typescript",
            "react",
            "node",
            "fastapi",
            "django",
            "flask",
            "aws",
            "gcp",
            "azure",
            "docker",
            "kubernetes",
            "sql",
            "postgres",
            "mysql",
            "mongodb",
            "redis",
            "qdrant",
            "langchain",
            "llm",
            "nlp",
            "machine learning",
            "deep learning",
            "pytorch",
            "tensorflow",
        ]
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
