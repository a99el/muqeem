# Muqeem Backend

FastAPI boilerplate for the Muqeem enterprise financial engine.

## Run locally

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8000
```

Health check:

```text
GET http://localhost:8000/api/v1/health
```

Credit risk sample:

```text
POST http://localhost:8000/api/v1/credit-risk/altman-z-score
```

This service is built for zero-data retention: calculation payloads are validated,
processed in memory, returned to the caller, and not persisted.

