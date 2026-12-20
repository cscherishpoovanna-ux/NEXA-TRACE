# NEXA TRACE — Session Rules

## Scope
- Do not run a "Phase 0" audit or produce standalone audit/summary reports unless asked.
- Updating README.md, docs/DECISIONS.md, database/documentation/schema.md and .env.example is allowed when a task requires it.

## Reading code
- Do not read auth.py in full. Use `grep -n` and read at most 60 lines around each match.
- For other files, read only what the task needs.

## Safety
- Never read, edit or print the contents of .env (editing .env.example is fine).
- Never open, modify or delete instance/*.db, and never write ad-hoc scripts that touch a database.
- Never edit alembic_version or existing migration files by hand. New migrations via `flask db migrate` are fine, then review the generated file.
- Never print real passwords, API keys, SMTP credentials or SECRET_KEY.
- In dev/test mode only, logging a one-time OTP to the console is allowed when email sending is suppressed.

## Verification
- Backend: run `pytest -v` and `ruff check .` from /backend.
- Frontend: run `npm test`, `npm run lint` and `npm run build` from /frontend.
- Do not commit or push.