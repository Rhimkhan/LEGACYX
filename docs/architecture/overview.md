# LEGACYX — Architecture Overview

**Full Name:** Autonomous AI-powered Enterprise Legacy Code Modernization, Intelligence, Security and Verification Platform  
**Status:** Day 1 Foundation (Frontend & Backend scaffolds complete; DB/Redis Docker config ready; live analysis & AI pipelines planned)

---

## 1. High-Level System Architecture

```mermaid
flowchart TB
    Web["apps/web\nNext.js 16 · React 19 · TS · Tailwind v4"]
    API["services/api\nFastAPI · Python 3.12 · Pydantic v2"]
    PG[("PostgreSQL 17 + pgvector\n(legacyx_db · localhost:5432)")]
    Redis[("Redis 7 Alpine\n(AOF persistent · localhost:6379)")]
    CI["code-intelligence/\n(Planned: AST, Graph, Rules)"]
    AI["ai-engine/\n(Planned: Agents, RAG, Workflows)"]
    Mod["modernization/\n(Planned: Rules, Transforms, Verify)"]
    Sec["security/\n(Planned: Scanners, Sandbox Policies)"]

    Web -->|"REST /api/v1 (planned wiring)"| API
    API -->|"SQLAlchemy async (asyncpg)"| PG
    API -->|"redis.asyncio"| Redis
    API -.-> CI
    API -.-> AI
    API -.-> Mod
    API -.-> Sec
```

---

## 2. Core Architectural Principles

1. **Evidence-First Intelligence:** Every finding, business rule, risk score, and modernization recommendation must trace to concrete snapshot artifacts (`commit_sha`, file path, line numbers, scanner output).
2. **Deterministic First, AI Second:** AST parsing, CVE/SAST scanning, build checks, and test execution rely on deterministic tools; LLMs synthesize meaning, plans, and bounded patches that are re-verified.
3. **Strict Sandbox Isolation:** Untrusted legacy repository code must never execute directly on host or API servers — only inside resource-capped, network-disabled (`--network=none`) containers.
4. **Human Approval Gates:** Creating or merging GitHub Pull Requests requires explicit human review and passing CI.
5. **Security & Secrets Hygiene:** Zero credentials committed to Git; `.env` is gitignored; database and cache ports bind exclusively to `127.0.0.1` in local development.

---

## 3. Day 1 Implementation Status (Honest Snapshot)

| Component | Monorepo Path | Day 1 Status | Notes |
| :--- | :--- | :--- | :--- |
| Frontend Console Shell | `apps/web/` | **Implemented (Sample Data)** | 7 routes, dark enterprise theme, ESLint & `tsc` passing |
| Backend API Foundation | `services/api/` | **Implemented** | FastAPI, `/`, `/health`, `/api/v1/status`, OpenAPI 3.1, Ruff & 10 pytest tests passing |
| Infrastructure Config | `docker-compose.yml`, `infrastructure/docker/` | **Configured (Runtime Pending)** | `pgvector/pgvector:pg17` + `redis:7-alpine` ready; blocked on host installing WSL2/Docker Desktop |
| CI Pipeline | `.github/workflows/ci.yml` | **Configured** | Frontend lint/typecheck + Backend lint/pytest |
| Shared Contracts | `packages/shared/` | **Placeholder** | OpenAPI/JSON schemas to be added with approved domain schema |
| Code Intelligence | `code-intelligence/` | **Placeholder** | Tree-sitter AST, dependency graph, business-rule extraction planned |
| AI Engine | `ai-engine/` | **Placeholder** | Multi-agent workflows, hybrid RAG, prompt registry planned |
| Modernization Engine | `modernization/` | **Placeholder** | Codemods, transformations, dual-snapshot verification planned |
| Security Tooling | `security/` | **Placeholder** | Semgrep/Trivy/Gitleaks adapters & sandbox profiles planned |

---

## 4. Planned Next Architectural Steps

1. Install WSL2 + Docker Desktop on local Windows host and verify live PostgreSQL (`pgvector`) + Redis containers.
2. Approve and migrate core database schema (organizations, users/RBAC, repositories, snapshots, analysis runs, findings, evidence refs, approval gates, audit logs).
3. Wire live frontend-to-backend health/status calls and GitHub App repository connection.
4. Implement isolated sandbox runner and deterministic static analysis pipeline before introducing AI agents.
