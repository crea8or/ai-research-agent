---
description: Review recent changes and bring PROJECT_GUIDE.md, AGENTS.md, README.md, and .env.example back in sync.
---

Review this project's current state and update the docs so a new model has accurate context:

1. Inspect `git status`, `git diff`, and `git log -5 --oneline`.
2. Read `AGENTS.md` (documentation sync checklist) and `PROJECT_GUIDE.md`.
3. Update `PROJECT_GUIDE.md` for any changed endpoints, models, schemas, services, repositories, tests, migrations, env vars, or flows.
4. Update `.env.example` for Settings env vars.
5. Update `AGENTS.md` for new conventions, commands, or traps; update `README.md` only for setup/entrypoint changes.
6. Run `python scripts/check_docs.py` and fix any reported gaps.

Do not change application behavior as part of this docs-only pass.
