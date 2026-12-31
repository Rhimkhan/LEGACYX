# LEGACYX

**Autonomous AI-powered enterprise legacy code modernization, intelligence, security and verification platform.**

![Status](https://img.shields.io/badge/status-day%201%20foundation-7f1d2e)
![License](https://img.shields.io/badge/license-MIT-green)

## Overview

LEGACYX is designed to help enterprise teams understand, analyze, secure, and modernize mission-critical legacy systems with **evidence-based AI**, **deterministic verification**, **isolated execution**, and **mandatory human approval gates**.

## Day 1 Status

- **Frontend (`apps/web`)**: Next.js 16 (App Router, TypeScript, Tailwind CSS v4, ESLint) with 7 dark enterprise pages running on clearly labelled sample data.
- **Backend (`services/api`)**: FastAPI (Python 3.12, Pydantic v2, SQLAlchemy async, Redis, Uvicorn) with `GET /`, `GET /health`, `GET /api/v1/status`, Swagger `/docs`, structured JSON logs, Ruff, and 10 passing `pytest` tests.
- **Database & Cache Config**: `docker-compose.yml` configured for `pgvector/pgvector:pg17` (`legacyx_db`) and `redis:7-alpine` with persistent volumes, health checks, and `127.0.0.1` localhost-only ports. *(Live container verification requires Docker Desktop + WSL2 installed locally.)*
- **CI & Governance**: GitHub Actions CI (`.github/workflows/ci.yml`), branch strategy (`main`, `develop`, `feature/*`), PR template, and 10-member team allocation documented in [docs/team.md](docs/team.md).

## Monorepo Structure

```text
LEGACYX/
├── .github/workflows/ci.yml      # Frontend lint/typecheck + Backend lint/tests
├── apps/web/                     # Next.js 16 enterprise console
├── services/api/                 # FastAPI control plane (Python 3.12)
├── packages/shared/              # Shared contracts & types (planned)
├── ai-engine/                    # Agents, workflows, RAG, prompts (planned)
├── code-intelligence/            # Parsers, dependency & business-logic analysis (planned)
├── modernization/                # Migration rules, transformations, verification (planned)
├── security/                     # Scanners, threat model & sandbox policies (planned)
├── testing/                      # Integration & E2E suites (planned)
├── infrastructure/docker/        # Postgres pgvector init SQL & Docker assets
├── docs/
│   ├── architecture/overview.md  # High-level architecture & Day 1 status
│   ├── api/                      # API docs
│   └── team.md                   # 10-member team allocation & governance
└── scripts/                      # Setup and automation scripts
```

## Quick Start (Local Windows PowerShell)

### 1. Environment Variables
```powershell
Copy-Item .env.example .env
# Edit .env locally with strong passwords. NEVER commit .env.
```

### 2. Infrastructure (Requires Docker Desktop + WSL2)
```powershell
docker compose up -d
docker compose ps
```

### 3. Backend (`services/api`)
```powershell
cd services/api
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\uvicorn.exe app.main:app --reload --host 127.0.0.1 --port 8000
# Checks:
.\.venv\Scripts\ruff.exe check app tests
.\.venv\Scripts\pytest.exe -v
```

### 4. Frontend (`apps/web`)
```powershell
cd apps/web
corepack pnpm install
corepack pnpm run dev
# Checks:
corepack pnpm run lint
corepack pnpm exec tsc --noEmit
```

## Documentation

- [Team Allocation & Governance](docs/team.md)
- [Architecture Overview](docs/architecture/overview.md)
- [Contributing Guidelines](CONTRIBUTING.md)
- [API Foundation Guide](services/api/README.md)

## Security Principles

- Never commit `.env`, API keys, tokens, or private keys.
- Never execute untrusted legacy repository code outside isolated sandboxes.
- Always require human approval and passing CI before merging to `main`.

## License

Licensed under the [MIT License](LICENSE).
