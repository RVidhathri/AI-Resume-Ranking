from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.resume_routes import router as resume_router
from app.api.search_routes import router as search_router
from app.core.config import settings
from app.db.database import init_db
from app.services.qdrant_store import ensure_collection


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: initialize database and Qdrant collection
    init_db()
    ensure_collection()
    yield
    # Shutdown: cleanup if needed


app = FastAPI(
    title=settings.APP_NAME,
    description="Semantic resume matching using embeddings and vector search",
    version="2.0.0",
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:3001", "http://127.0.0.1:3001"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(resume_router, prefix="/api")
app.include_router(search_router, prefix="/api")

# Health endpoint (must be before static files)
@app.get("/health")
def health() -> dict:
    return {"status": "ok", "version": "2.0.0"}

# Serve static files (UI) at root
app.mount("/", StaticFiles(directory="static", html=True), name="static")
