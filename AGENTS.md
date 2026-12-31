# AGENTS.md

`PROJECT_GUIDE.md` is the maintained architecture/flow reference; update it in the same change when folders, endpoints, models, env vars, or main flows change. Update `README.md` only for setup/entrypoint changes. Keep this file limited to non-obvious, verified guidance.

New to this project? Read `PROJECT_GUIDE.md` and check `git status` plus `git log -5 --oneline` before changing anything; this file lists conventions and traps that are easy to miss.

## Documentation sync (definition of done)

Keep docs current in the same change; do not leave stale handoff notes for the next model. Before finishing a task:

- New/changed endpoint or main flow → update the `PROJECT_GUIDE.md` endpoint table and relevant flow section.
- New/changed model, repository, schema, service, or test → update the `PROJECT_GUIDE.md` folder structure and test inventory.
- New/changed migration → update the migration notes in `PROJECT_GUIDE.md` and `AGENTS.md`.
- New/changed setting/env var → update `PROJECT_GUIDE.md` Configuration, `.env.example`, and `AGENTS.md` if operational behavior changes.
- New convention, trap, or command → update `AGENTS.md` only.
- Setup/entrypoint change → update `README.md` (and `PROJECT_GUIDE.md` if flows changed).
- Always run `python scripts/check_docs.py`; it is also enforced by CI and the pre-commit hook. The checker catches missing route/model/schema/service/repository/test/env-var references, not semantic staleness — review prose too.
- In OpenCode, `/sync-docs` runs this review/update pass. In Claude Code, `CLAUDE.md` imports this file.

## Toolchain

- Python 3.15+ and Node.js 26+ are required (Docker uses Python 3.15.2 and Node 26 Alpine). `backend/app/dependencies.py` uses Python 3.14+ unparenthesized `except A, B:` syntax; do not rewrite it for older interpreters.
- Frontend: React 19, Vite 8, TypeScript 7, Tailwind 4, and **oxlint** (not ESLint). There is no frontend test runner.
- Live chat needs Ollama on the host with the configured model pulled (`ollama pull llama3.2:1b` by default). Backend tests do not need it; live evaluation runs (the deterministic harness and Ragas `tests/evaluation/run_evaluation.py`) do.
- Evaluation now has both the hand-written harness (fact coverage + LLM judge) and Ragas RAG metrics. `ragas`, `openai`, and `datasets` are required in `backend/requirements.txt` because `tests/evaluation/` imports them in the default pytest suite; Ragas tests mock live calls and need no Ollama.
- Settings load `.env` from the process CWD; `DATABASE_URL` and `JWT_SECRET_KEY` are required. Root `.env` is for Compose (hostnames `db` and `host.docker.internal`); local runs need `localhost` values or exported env vars. `.env.example` placeholders are not valid as-is (`JWT_ALGORITHM=hashing_algorithm` must be `HS256`).

## Backend commands (from `backend/`)

- `python -m pytest` — all tests; `python -m pytest -m unit` / `-m integration` for one marker.
- Single test: `python -m pytest tests/integration/test_chat.py::test_chat_creates_conversation`
- Evaluation inside Compose: `docker compose exec backend python -m app.evaluation.runner` (live Ollama; reads `backend/evaluations/datasets/general_qa.json`, writes `backend/evaluation-report.json`).
- `python -m ruff check app tests --fix`
- `python -m ruff format app tests`
- `python -m ruff check app tests && python -m ruff format --check app tests`
- Tests use SQLite and override `get_session`; no PostgreSQL, Alembic, or Ollama is needed for the default suite. Chat tests patch `chat_service.generate_response` (imported by name, returning `LLMResult`) and `chat_service.summarize_conversation`; stubs must accept `history`, `summary`, and `memories` keyword arguments. Tests that need a real `users.id` (memory records, conversations) use the `user` fixture from `conftest.py`.
- PostgreSQL/pgvector integration tests (`test_vector_repository.py`, `test_document_ingestion.py`) use the `pg_session` fixture and are skipped locally unless `TEST_DATABASE_URL` points at a dedicated database ending in `_test`. They run in CI. Because `pytest-asyncio` is not installed, call async functions such as `ingest_document()` through `asyncio.run()` inside sync tests; patch `app.services.document_ingestion_service.generate_embeddings` (imported by name) with an async stub.
- New pytest markers must be registered in `pytest.ini`; `--strict-markers` is enabled.

## Backend conventions

- Keep HTTP concerns in `backend/app/routes.py` and business/transaction logic in `services/`. Repositories such as `user_repository.py` and `memory_repository.py` add/flush only; services commit/rollback.
- All endpoints are registered in `routes.py`. CORS only allows GET/POST from `FRONTEND_URL`; `DELETE /ai/memories/{memory_id}` exists, so extend `allow_methods` in `main.py` before calling it from the browser.
- Import new SQLModel models in `app/models/__init__.py` so Alembic autogenerate and test metadata include them (adding a name only to `__all__` is not enough; this is why `Memory` was once invisible to autogenerate). Tests build schema from metadata, not migrations.
- Chat context is built in `chat_service.py`: when unsummarized messages exceed `MAX_UNSUMMARIZED_MESSAGES` (10), all but the newest `RECENT_MESSAGES_KEPT` (4) are summarized into `Conversation.summary` and `summarized_message_count` advances. Summaries are merged, not replaced. `prompt_service.build_messages(history, summary, memories)` then adds the base system prompt, an optional second system message with summary and up to 10 recent memories, and the history.
- `POST /ai/chat/stream` (in `streaming_chat_service.py`) streams SSE events (`token`, `usage`, `done`, `error`) via `utils/sse.py`; auth/request errors return normal HTTP status codes, but ownership and generation failures become SSE `error` events. It saves the assistant message only after a `usage` event, rolls back on failure, and **does not run automatic conversation summarization** — keep that in mind when changing chat behavior. Streaming tests patch `app.services.streaming_chat_service.stream_response` with async generators yielding `token`/`usage` dicts.
- `embedding_service.generate_embeddings()` calls Ollama `/api/embed` with `OLLAMA_EMBEDDING_MODEL`/`EMBEDDING_DIMENSIONS` (`nomic-embed-text`/`768`) and needs `ollama pull nomic-embed-text`. Document ingestion uses it to embed chunks stored in `document_chunks`; chat/memory retrieval still does not call it.
- Document endpoints in `routes.py` use required `SessionDep`/`CurrentUser` parameters with no `= None` defaults (`file: UploadFile = File(...)` goes last). `POST /documents/upload` reads at most `MAX_FILE_SIZE + 1` bytes, rejects non-PDF/TXT (`415`), oversized (`413`), and validation/extraction failures (`422`); `GET /documents` lists only the caller's documents. Extraction validates PDF `%PDF-` headers and UTF-8/no-NUL TXT content, not just extensions; proxy-level size limits and malware scanning remain production deployment concerns (`PROJECT_GUIDE.md`).

## Database changes

- Model changes require a reviewed Alembic migration; CI runs `alembic check` and fails on metadata drift. Revisions: `46959bd31dbc` added `memories`, `conversations.summary`, and `conversations.summarized_message_count`; `c65c0c6ed487` added `document_chunks` with pgvector; `f5e7f7d8473c` added `documents` and linked `document_chunks.document_id` to it (resized to 36 chars).
- From the repo root in PowerShell: `.\backend\migrate.ps1 -Message "describe schema change"` (generates in Docker and applies only after you type `APPLY`).
- Manual alternative with the backend container running: `docker compose exec backend python -m alembic revision --autogenerate -m "..."`, review the new file in `backend/migrations/versions/`, then `docker compose exec backend python -m alembic upgrade head`.
- CI applies migrations to SQLite (`sqlite:///./test.db`) while runtime uses PostgreSQL; migrations must work on both.
- Never edit an applied migration; add a new revision. Compose startup runs `alembic upgrade head` automatically.

## Frontend (from `frontend/`)

- `npm run lint` (oxlint) and `npm run build` (`tsc -b && vite build`; this is also the typecheck). No test script exists.
- `VITE_API_BASE_URL` defaults to `http://localhost:8000` in `client.ts` and `authService.ts`, but **not** in `services/api/chat.ts` or `services/api/streamChat.ts`; set it (for example in `frontend/.env.local`) when running outside Compose, or chat requests go to `undefined/ai/chat...`.
- `services/api/ai.ts` is legacy: `/ai/generate` is no longer registered. `ChatPage` uses `services/api/streamChat.ts` (SSE from `/ai/chat/stream`, with `AbortController` for the Stop button); `services/api/chat.ts` is the non-streaming `/ai/chat` helper and is no longer used by the page.
- The access token lives only in React state (`features/auth/authContext.ts`), not localStorage; reloads sign the user out.

## Docker and CI

- `docker compose up --build`. Backend startup: `alembic upgrade head` → Uvicorn with reload. Startup tests are opt-in (`TEST_MODE`, `none` in Compose by default); when enabled, failures block startup. Run tests in CI or with `docker compose exec backend python -m pytest`.
- Restart for startup changes with `docker compose restart backend`. Recreate the backend after `.env` changes (for example `docker compose up -d --force-recreate backend`); add `--build` for Dockerfile or entrypoint changes.
- `docker compose down -v` deletes all PostgreSQL data and registered accounts.
- CI (`.github/workflows/ci.yml`) runs on main pushes and PRs to main: backend migration check + Ruff + `scripts/check_docs.py` + pytest; frontend `npm ci`, lint, and build. Feature-branch pushes alone do not trigger it.
- Pre-commit hook: enable once per clone with `python scripts/install_hooks.py` (idempotent; sets `core.hooksPath=.githooks` and the hook executable bit on POSIX). It runs Ruff (requires local `python -m ruff` from `backend/requirements.txt`) and `scripts/check_docs.py`; Ruff fixes pause the commit until staged, and missing docs references block it.
