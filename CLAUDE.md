# NEXA TRACE — Session Rules
- Never run a "Phase 0" audit or generate markdown reports unless explicitly asked.
- Never read auth.py in full; use grep -n and read at most 60 lines around matches.
- Never touch .env, instance/*.db, alembic_version, or run ad-hoc DB scripts.
- Never print passwords, tokens, or secrets.
- Verify backend changes strictly via pytest.
