# LEGACYX API (`services/api`)

FastAPI control plane foundation targeting Python 3.12.

## Structure

```text
app/
  main.py            # FastAPI app factory, lifespan, CORS, Swagger/OpenAPI
  api/
    router.py        # GET /, GET /health
    dependencies.py  # Dependency providers (settings, DB, Redis, status service)
    v1/
      router.py      # /api/v1 router
      status.py      # GET /api/v1/status
  core/              # Config, structured JSON logging, exceptions, DB & Redis managers
  models/            # SQLAlchemy Base & mixins (no business tables yet)
  schemas/           # Standardized API/error/status Pydantic models
  services/          # SystemStatusService (real runtime & dependency probes)
  repositories/      # Future data-access boundary
  middleware/        # Request ID, structured access log, baseline security headers
  utils/             # UTC timestamps & URL credential redaction
tests/               # Pytest automated test suite
```

## Setup & Commands (PowerShell)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt

# Run API server
.\.venv\Scripts\uvicorn.exe app.main:app --reload --host 127.0.0.1 --port 8000

# Quality checks
.\.venv\Scripts\ruff.exe check app tests
.\.venv\Scripts\pytest.exe -v
```

## Initial Endpoints

- `GET /` — API root metadata and route links
- `GET /health` — Live health probe (`postgresql` and `redis` report `not_configured`, `connected`, or `unreachable`)
- `GET /api/v1/status` — Real runtime status, uptime, dependency states, and pending modules list
- `GET /docs` — Swagger UI (`GET /openapi.json` for schema, `GET /redoc` for ReDoc)
