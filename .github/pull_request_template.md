# Pull Request Checklist

## Summary
<!-- Briefly describe what changed and why. -->

## Linked Issue / Milestone
Closes #

## Type of Change
- [ ] Feature
- [ ] Bug fix
- [ ] Security / hardening
- [ ] Documentation / governance
- [ ] Infrastructure / CI

## Verification Evidence
<!-- Paste real test/lint output confirming changes were verified. -->
- [ ] Frontend: `pnpm run lint` and `pnpm exec tsc --noEmit` (if `apps/web` touched)
- [ ] Backend: `ruff check app tests` and `pytest -v` (if `services/api` touched)
- [ ] No `.env`, secrets, credentials, or private keys committed
- [ ] Untrusted legacy code is never executed outside isolated sandboxes
- [ ] Incomplete features / placeholders are clearly noted
