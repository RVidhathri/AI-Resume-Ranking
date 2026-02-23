from __future__ import annotations

from abc import ABC, abstractmethod
from functools import lru_cache
from typing import List

import google.generativeai as genai
from fastembed import TextEmbedding

from app.core.config import settings


# ============================================================
# Base interface
# ============================================================
class Embedder(ABC):
    @abstractmethod
    def embed(self, text: str) -> List[float]:
        ...


# ============================================================
# Local Embedder (FastEmbed)
# ============================================================
class LocalEmbedder(Embedder):
    def __init__(self) -> None:
        self.model = TextEmbedding(model_name=settings.EMBEDDING_MODEL_LOCAL)

    def embed(self, text: str) -> List[float]:
        vec = next(self.model.embed([text]))
        vec = vec.tolist()
        if len(vec) != settings.EMBEDDING_DIM:
            raise RuntimeError(
                f"Embedding dimension mismatch: got {len(vec)}, "
                f"expected {settings.EMBEDDING_DIM}"
            )
        return vec


# ============================================================
# Gemini Embedder (PRIMARY)
# ============================================================
class GeminiEmbedder(Embedder):
    def __init__(self) -> None:
        if not settings.GEMINI_API_KEY:
            raise RuntimeError("GEMINI_API_KEY is required")

        genai.configure(api_key=settings.GEMINI_API_KEY)

    def embed(self, text: str) -> List[float]:
        resp = genai.embed_content(
            model=f"models/{settings.EMBEDDING_MODEL_GEMINI}",
            content=text,
            task_type="retrieval_document",
        )

        vec = resp["embedding"]

        if len(vec) != settings.EMBEDDING_DIM:
            raise RuntimeError(
                f"Embedding dimension mismatch: got {len(vec)}, "
                f"expected {settings.EMBEDDING_DIM}"
            )

        return vec


# ============================================================
# Factory (single instance)
# ============================================================
@lru_cache(maxsize=1)
def get_embedder() -> Embedder:
    provider = (settings.EMBEDDING_PROVIDER or "local").lower()

    if provider == "local":
        return LocalEmbedder()
    elif provider == "gemini":
        return GeminiEmbedder()
    else:
        raise RuntimeError(
            "Unsupported embedding provider. Use 'local' or 'gemini'."
        )


# ============================================================
# Public API
# ============================================================
def embed_text(text: str) -> List[float]:
    return get_embedder().embed(text)
