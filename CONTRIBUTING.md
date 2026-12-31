# Contributing to LEGACYX

Welcome to LEGACYX. Follow these engineering governance rules so our 10-member team can collaborate safely and ship verified code.

## Branching Model

- **`main`** — Protected branch. Direct pushes are disallowed. Requires **at least 1 approving PR review** and **passing CI checks**.
- **`develop`** — Integration branch for approved features.
- **`feature/<name>`** — Short-lived task branches created from `develop` (for example: `feature/frontend-dashboard`, `feature/backend-api`, `feature/ai-agent-architecture`, `feature/rag-engine`, `feature/database-schema`, `feature/security-scanner`, `feature/docker-setup`, `feature/test-framework`).
- Use `fix/<short-name>`, `docs/<short-name>`, or `security/<short-name>` for focused maintenance PRs.

## Commit Conventions

Follow [Conventional Commits](https://www.conventionalcommits.org/):
- `feat(api): add real dependency health probes`
- `fix(web): resolve mobile sidebar keyboard trap`
- `docs(team): update 10-member ownership table`
- `ci: add frontend and backend verification workflow`

## Mandatory Local Checks Before Opening a PR

**Frontend (`apps/web`):**
```powershell
corepack pnpm run lint
corepack pnpm exec tsc --noEmit
```

**Backend (`services/api`):**
```powershell
.\.venv\Scripts\ruff.exe check app tests
.\.venv\Scripts\pytest.exe -v
```

## Pull Request Process

1. Open a Pull Request targeting `develop` (or `main` for release promotion).
2. Complete the checklist in `.github/pull_request_template.md` with **real verification output**.
3. Link the corresponding GitHub Issue and Milestone.
4. Wait for CI (`Frontend Lint & Typecheck` and `Backend Lint & Tests`) to pass and at least one peer/code-owner approval before merging.

## Security Hygiene

- **Never** commit `.env`, credentials, API keys, tokens, or private keys.
- **Never** execute untrusted legacy repository code outside isolated sandboxes (`--network=none`).
- **Never** claim unverified or unavailable functionality is complete.
