# AGENTS.md

`PROJECT_GUIDE.md` is the maintained architecture/flow reference; update it in the same change when folders, endpoints, models, env vars, or main flows change. Update `README.md` only for setup/entrypoint changes. Keep this file limited to non-obvious, verified guidance.

## Toolchain

- Python 3.15+ and Node.js 26+ are required (Docker uses Python 3.15.2 and Node 26 Alpine). `backend/app/dependencies.py` uses Python 3.14+ unparenthesized `except A, B:` syntax; do not rewrite it for older interpreters.
- Frontend: React 19, Vite 8, TypeScript 7, Tailwind 4, and **oxlint** (not ESLint). There is no frontend test runner.
- Live chat needs Ollama on the host with the configured model pulled (`ollama pull llama3.2:1b` by default). Backend tests do not need it.
- Settings load `.env` from the process CWD; `DATABASE_URL` and `JWT_SECRET_KEY` are required. Root `.env` is for Compose (hostnames `db` and `host.docker.internal`); local runs need `localhost` values or exported env vars. `.env.example` placeholders are not valid as-is (`JWT_ALGORITHM=hashing_algorithm` must be `HS256`).

## Backend commands (from `backend/`)

- `python -m pytest` — all tests; `python -m pytest -m unit` / `-m integration` for one marker.
- Single test: `python -m pytest tests/integration/test_chat.py::test_chat_creates_conversation`
- `python -m ruff check app tests --fix`
- `python -m ruff format app tests`
- `python -m ruff check app tests && python -m ruff format --check app tests`
- Tests use SQLite and override `get_session`; no PostgreSQL, Alembic, or Ollama is needed. Chat tests patch `chat_service.generate_response` (imported by name, returning `LLMResult`), not `llm_service.generate_response`.
- New pytest markers must be registered in `pytest.ini`; `--strict-markers` is enabled.

## Backend conventions

- Keep HTTP concerns in `backend/app/routes.py` and business/transaction logic in `services/`. Repositories such as `user_repository.py` add/flush only; services commit/rollback.
- All endpoints are registered in `routes.py`. CORS only allows GET/POST from `FRONTEND_URL`; update `main.py` before adding other methods.
- Register new SQLModel models in `app/models/__init__.py` so Alembic autogenerate and test metadata include them. Tests build schema from metadata, not migrations.

## Database changes

- Model changes require a reviewed Alembic migration; CI runs `alembic check` and fails on metadata drift.
- From the repo root in PowerShell: `.\backend\migrate.ps1 -Message "describe schema change"` (generates in Docker and applies only after you type `APPLY`).
- Manual alternative with the backend container running: `docker compose exec backend python -m alembic revision --autogenerate -m "..."`, review the new file in `backend/migrations/versions/`, then `docker compose exec backend python -m alembic upgrade head`.
- CI applies migrations to SQLite (`sqlite:///./test.db`) while runtime uses PostgreSQL; migrations must work on both.
- Never edit an applied migration; add a new revision. Compose startup runs `alembic upgrade head` automatically.

## Frontend (from `frontend/`)

- `npm run lint` (oxlint) and `npm run build` (`tsc -b && vite build`; this is also the typecheck). No test script exists.
- `VITE_API_BASE_URL` defaults to `http://localhost:8000` in `client.ts` and `authService.ts`, but **not** in `services/api/chat.ts`; set it (for example in `frontend/.env.local`) when running outside Compose, or chat requests go to `undefined/ai/chat`.
- `services/api/ai.ts` is legacy: `/ai/generate` is no longer registered. Use `/ai/chat` via `services/api/chat.ts`.
- The access token lives only in React state (`features/auth/authContext.ts`), not localStorage; reloads sign the user out.

## Docker and CI

- `docker compose up --build`. Backend startup: `alembic upgrade head` → selected tests (`TEST_MODE`, default `all`; `RUN_COVERAGE`, default `true`) → Uvicorn with reload. Failed tests block startup.
- Rerun startup checks with `docker compose restart backend`. Recreate the backend after `.env` changes (for example `docker compose up -d --force-recreate backend`); add `--build` for Dockerfile or entrypoint changes.
- `docker compose down -v` deletes all PostgreSQL data and registered accounts.
- CI (`.github/workflows/ci.yml`) runs on main pushes and PRs to main: backend migration check + Ruff + pytest; frontend `npm ci`, lint, and build. Feature-branch pushes alone do not trigger it.
- Optional Ruff pre-commit hook: `git config core.hooksPath .githooks` once per clone (requires local `python -m ruff`). It auto-fixes and blocks the commit until fixes are staged.
