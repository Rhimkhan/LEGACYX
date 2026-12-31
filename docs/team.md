# LEGACYX Team Allocation & Engineering Governance

**Team Size:** 10 Engineers · **Timeline:** 60 Days  
**Primary Branches:** `main` (protected release branch), `develop` (integration branch)

---

## 1. 10-Member Role Allocation

| Member | Role | Primary Ownership (Monorepo Paths) | Core Responsibilities | Review Partner |
| :--- | :--- | :--- | :--- | :--- |
| **Member 1** | **Team Lead & System Architect** | `docs/architecture/`, `packages/shared/`, `.github/` | System architecture, ADRs, API/data contracts, branch protection, cross-pod technical decisions, final PR approvals & milestone reviews | Member 4 |
| **Member 2** | **AI/ML Engineer (Lead)** | `ai-engine/agents/`, `ai-engine/workflows/` | Multi-agent orchestration (LangGraph), stateful checkpointing, human-in-the-loop approval gates, model gateway abstraction | Member 3 |
| **Member 3** | **AI/ML Engineer** | `ai-engine/rag/`, `ai-engine/prompts/` | Hybrid RAG pipeline (BM25 + pgvector + graph context), versioned prompt registry, grounding & evaluation harness | Member 2 |
| **Member 4** | **Backend Engineer (Lead)** | `services/api/app/api/`, `services/api/app/core/`, `services/api/app/services/` | FastAPI control plane, API versioning (`/api/v1`), Auth/RBAC, structured logging, error contracts, GitHub App backend integration | Member 5 |
| **Member 5** | **Backend Engineer** | `services/api/app/models/`, `services/api/app/schemas/`, `services/api/app/repositories/`, `modernization/` | Approved database schema & Alembic migrations, SQLAlchemy repositories, Redis job state, report export engine & PR composer | Member 4 |
| **Member 6** | **Frontend Engineer (Lead)** | `apps/web/src/app/`, `apps/web/src/components/layout/` | Next.js App Router architecture, navigation, API client integration, Settings/Reports/Verification views, accessibility standards | Member 7 |
| **Member 7** | **Frontend Engineer** | `apps/web/src/components/dashboard/`, `apps/web/src/components/architecture/`, `apps/web/src/components/security/` | Interactive architecture dependency graph, Repository Explorer, Security findings & evidence viewers, responsive UI & diff inspection | Member 6 |
| **Member 8** | **Code Intelligence & Security Engineer** | `code-intelligence/`, `security/` | Tree-sitter AST parsing, dependency & call-graph analysis, business-rule slicing, Semgrep/Trivy/Gitleaks SARIF integration, threat model & redaction | Member 1 |
| **Member 9** | **DevOps Engineer** | `infrastructure/`, `docker-compose.yml`, `.github/workflows/`, `scripts/` | Docker Compose (PostgreSQL+pgvector, Redis), isolated sandbox containers (`--network=none`), CI/CD pipelines, secrets hygiene & observability | Member 10 |
| **Member 10** | **QA Engineer** | `testing/`, `services/api/tests/` | Automated unit/integration/E2E test frameworks, legacy sample fixture validation, dual-snapshot behavior regression checks, release sign-off | Member 9 |

---

## 2. Branching & Release Workflow

- **`main`** — Protected production-ready branch. Requires **at least 1 approving PR review** and **passing CI checks** (`Frontend Lint & Typecheck`, `Backend Lint & Tests`). Direct pushes are prohibited.
- **`develop`** — Active integration branch for completed Day/Sprint features.
- **Active Feature Branches:**
  - `feature/frontend-dashboard` — UI shell, views, and component architecture (Members 6–7)
  - `feature/backend-api` — FastAPI control plane & core services (Members 4–5)
  - `feature/ai-agent-architecture` — Multi-agent orchestration design (Member 2)
  - `feature/rag-engine` — Hybrid retrieval & prompt management (Member 3)
  - `feature/database-schema` — Approved relational + pgvector migrations (Members 4–5)
  - `feature/security-scanner` — AST, SAST/SCA/secrets scanners (Member 8)
  - `feature/docker-setup` — Containers, compose, and sandboxes (Member 9)
  - `feature/test-framework` — Automated testing & verification suites (Member 10)

---

## 3. Code Quality Gates (Mandatory)

| Layer | Required Checks |
| :--- | :--- |
| **Frontend (`apps/web`)** | `pnpm run lint` (ESLint) and `pnpm exec tsc --noEmit` (TypeScript strict check) |
| **Backend (`services/api`)** | `ruff check app tests` (Ruff lint + security rules) and `pytest -v` (automated tests) |
| **Security Hygiene** | Never commit `.env`, API keys, tokens, or private keys; never run untrusted repo code outside isolated containers |

---

## 4. Issue Tracking & Governance Cadence

- **Labels:** `frontend`, `backend`, `ai-ml`, `security`, `database`, `devops`, `testing`, `documentation`, `priority-high`, `bug`.
- **Project Board Columns:** `Backlog` → `Todo` → `In Progress` → `In Review` → `Done`.
- **Review Cadence:**
  - Daily 15-minute blocker sync across pods.
  - Every task tracked as a GitHub Issue assigned to a Milestone.
  - Architecture or schema changes documented under `docs/architecture/` before implementation.
  - No PR is merged with unverified claims or failing CI.
