# AI-Based Resume Matching System (FastAPI + Qdrant)

## Requirements

- Python 3.10+
- Docker (for Qdrant)

## Setup

1. Create a virtual environment and install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Start Qdrant:

```bash
docker compose up -d
```

3. Create your `.env` (optional):

```bash
cp .env.example .env
```

4. Run the API:

```bash
uvicorn main:app --reload
```

API will be available at `http://localhost:8000`.

## Endpoints

- `GET /health`
- `POST /upload-resume` (multipart)
- `POST /match-resumes` (JSON)

## Sample requests

### Upload resume

```bash
curl -X POST "http://localhost:8000/upload-resume" \
  -F "file=@/path/to/resume.pdf" \
  -F "location=Bengaluru" \
  -F "years_experience=4"
```

Sample response:

```json
{
  "resume_id": "b8df8c69-0d8b-4f3b-9d5f-29b08f8dd10a",
  "skills": ["python", "fastapi", "docker"],
  "years_experience": 4,
  "location": "Bengaluru"
}
```

If the resume is a duplicate (same SHA-256), the API returns `409`.

### Match resumes

```bash
curl -X POST "http://localhost:8000/match-resumes" \
  -H "Content-Type: application/json" \
  -d '{
    "job_description": "Looking for a FastAPI engineer with Python and Docker experience.",
    "top_k": 5,
    "filters": {
      "skills": ["python"],
      "min_years_experience": 2,
      "location": "Bengaluru"
    }
  }'
```

Sample response:

```json
{
  "results": [
    {
      "resume_id": "b8df8c69-0d8b-4f3b-9d5f-29b08f8dd10a",
      "similarity_score": 0.83,
      "matched_skills": ["docker", "fastapi", "python"]
    }
  ]
}
```

## Notes

- The system performs **semantic matching** using embeddings and **cosine similarity**.
- Qdrant uses **HNSW** indexing and is configured at app startup.
- Original resume files are stored on disk under `RESUME_STORAGE_DIR` with restrictive file permissions.
