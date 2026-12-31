# Project Guide

This is the single maintained reference for understanding and extending the AI Research & Execution Agent.

Keep this file updated whenever a folder, service, endpoint, data model, external integration, or important code flow changes.

## What this project is

A small full-stack **AI Research & Execution Agent** with application health checks, user registration and JWT authentication, and basic authenticated chat backed by Ollama.

```text
Browser
  ↓ HTTP
React frontend
  ↓ REST API
FastAPI backend
  ├─ SQL → PostgreSQL
  └─ HTTP → Ollama
```

The project is at the application-foundation stage. User authentication, basic authenticated chat, token-budgeted context-window selection, token usage tracking, persistent per-user memories, automatic conversation summarization, SSE streaming responses, local text embedding generation, document upload/ingestion with pgvector storage, and a lightweight evaluation harness are implemented. Embedding generation (`embedding_service.py`) calls Ollama's `/api/embed` and is used by document ingestion to embed stored chunks; it is not yet wired into chat/memory retrieval. Each chat request loads the conversation's stored summary plus the 10 most recently saved user memories and sends them as extra system context. When the unsummarized history exceeds 10 messages, older messages are folded into the stored summary and only the newest 4 previous messages are sent verbatim; subsequent summaries are merged into the existing one. The frontend chat page streams replies token by token through `POST /ai/chat/stream` and can abort an in-progress response. The evaluation harness runs a small question-answer dataset through the LLM service, combines deterministic expected-fact coverage with an LLM-as-judge rubric, prints aggregate metrics, and writes a JSON report. The dashboard polls backend, database, and Ollama health plus an application overview (uptime, table counts, and in-memory chat metrics) every 20 seconds. Conversation loading, improved token lifecycle, and Markdown rendering remain future milestones. Versioned prompt templates are also not implemented yet.

Today's implementation is the first working version, not the final production architecture. The following improvements are future work:

| Current implementation | Future improvement |
| --- | --- |
| Character-based token estimation (`4` chars/token) & sliding window | Tokenizer-exact counting |
| Fixed message-count threshold before summarization | Token-budget-based summarization trigger |
| 10 most recent memories, no relevance ranking | Embedding/vector memory retrieval (embedding generation exists; retrieval not wired) |
| Basic system prompt | Versioned prompt templates |
| SSE streaming chat endpoint (skips automatic summarization) | Shared chat flow so streaming and non-streaming stay in sync |
| Non-streaming `/ai/chat` endpoint | Unified chat transport |
| Local Ollama | Pluggable model providers |
| Basic error handling | Retry, timeout, and observability policies |
| Hand-written evaluation harness (fact coverage + single-model judge) | Framework-backed evaluation, tracing, and experiment tracking |
| Basic chat UI | Full conversation management |

## Folder structure

- `frontend/` — React + TypeScript user interface.
- `frontend/src/main.tsx` — imports global styles and mounts the React application in `StrictMode`.
- `frontend/src/app/App.tsx` — provides the React Router configuration to the application.
- `frontend/src/app/router.tsx` — maps the dashboard and chat routes to the application layout, with standalone login and registration routes.
- `frontend/src/components/layout/` — shared application shell: header, sidebar, and nested route outlet.
- `frontend/src/components/ui/` — reusable UI primitives such as cards and status badges.
- `frontend/src/features/auth/` — login and registration pages plus authentication API calls.
- `frontend/src/features/auth/authContext.ts` — in-memory access-token context shared by login and the app layout.
- `frontend/src/features/auth/authService.ts` — login, registration, and authenticated profile requests.
- `frontend/src/features/dashboard/` — dashboard page and system-health presentation (backend, database, Ollama, application info, table counts, and chat metrics cards).
- `frontend/src/features/chat/` — basic authenticated chat page.
- `frontend/src/hooks/useSystemHealth.ts` — loads the four dashboard health/overview requests in parallel with independent error handling, tracks the last check time and API response time, and re-polls every 20 seconds.
- `frontend/src/services/api/` — shared API client (with `apiGetHealth` accepting structured JSON on `503`) and health endpoint functions.
- `frontend/src/services/api/chat.ts` — non-streaming authenticated chat helper for `POST /ai/chat`; the chat page no longer uses it.
- `frontend/src/services/api/streamChat.ts` — SSE client for `POST /ai/chat/stream`; reads the response stream, parses `token`/`done`/`error` events, and accepts an `AbortSignal` to stop generation. It reads `VITE_API_BASE_URL` without the localhost fallback used elsewhere.
- `frontend/src/services/api/ai.ts` — legacy helper for `/ai/generate`; that route is no longer registered and this helper is not used by the chat page.
- `frontend/src/types/api.ts` — TypeScript response types for health endpoints.
- `frontend/src/index.css` — global styles and Tailwind CSS entry point.
- `frontend/package.json` — React, React Router, Vite, Tailwind CSS dependencies, and commands.
- `backend/` — Python FastAPI API.
- `backend/app/main.py` — application entrypoint; loads settings, logging, CORS, exception handling, and routes.
- `backend/app/config.py` — typed application settings loaded from `.env` using Pydantic.
- `backend/app/database.py` — creates the SQLModel engine and database session generator.
- `backend/app/dependencies.py` — defines the reusable database session dependency and authenticated-user dependency.
- `backend/app/routes.py` — HTTP endpoint definitions.
- `backend/app/models/user.py` — SQLModel user table with a unique email column.
- `backend/app/models/conversation.py` and `backend/app/models/message.py` — persistent conversation ownership, an optional `summary`, the number of messages already folded into that summary (`summarized_message_count`), and ordered chat messages.
- `backend/app/models/memory.py` — per-user long-term memory records (`content`, `memory_type`, `created_at`).
- `backend/app/models/document.py` — uploaded document records (`id` UUID string, `user_id`, `filename`, `content_type`, `file_size`, `status`, `chunk_count`, `created_at`).
- `backend/app/models/document_chunk.py` — per-user document chunks (`document_id`, `content`, `metadata`, `created_at`) with a `vector(768)` embedding (`pgvector`) indexed by an `hnsw` cosine-distance index on PostgreSQL; `user_id` and `document_id` are also indexed. It is imported in `app/models/__init__.py`.
- `backend/app/schemas/document.py` — `DocumentResponse` schema returned by document endpoints.
- `backend/app/services/chunking_service.py` — cleans extracted text and splits it into overlapping chunks (default 1000 characters with 200-character overlap).
- `backend/app/services/document_extraction_service.py` — extracts page text from uploaded PDF (`pypdf`) and UTF-8 TXT files; validates content before parsing (PDF must start with `%PDF-`, TXT must be valid UTF-8 without NUL bytes) and raises `ValueError` for unsupported or unreadable files.
- `backend/app/services/retrieval_service.py` — performs document search/retrieval using vector similarity.
- `backend/app/services/document_ingestion_service.py` — validates extension/size/emptiness, creates a `processing` document, extracts and chunks text, generates embeddings through `embedding_service.generate_embeddings()`, stores chunks via `vector_repository`, and marks the document `completed` or `failed`. `MAX_FILE_SIZE` is 10 MB.
- `backend/app/schemas/auth.py` — Pydantic request and response schemas for registration and login.
- `backend/app/schemas/chat.py` — chat request and response schemas, including conversation, message, and token-usage fields (`prompt_tokens`, `completion_tokens`, `total_tokens`).
- `backend/app/schemas/memory.py` — memory creation (1–2000 characters) and response schemas.
- `backend/app/schemas/retrieval.py` — `RetrievalRequest` and `RetrievalResponse` schemas for document search.
- `backend/app/schemas/rag.py` — `RAGRequest` and `RAGResponse` schemas for RAG requests and answers.
- `backend/app/schemas/llm.py` — `LLMUsage` and `LLMResult` schemas for Ollama token counts and response content.
- `backend/app/security/auth.py` — password hashing/verification and JWT creation/decoding.
- `backend/app/services/auth_service.py` — user registration and credential authentication logic.
- `backend/app/repositories/` — database access operations used by backend services.
- `backend/app/repositories/user_repository.py` — user lookup by email or ID and user creation; it flushes changes but leaves transaction control to the service.
- `backend/app/repositories/memory_repository.py` — creates memories and lists a user's memories newest-first; it only adds/flushes, so the service owns the transaction.
- `backend/app/repositories/keyword_repository.py` — performs full-text search using PostgreSQL `plainto_tsquery` and `ts_rank_cd`; filters by `user_id` and `document_id`; respects `limit` parameter.
- `backend/app/repositories/document_repository.py` — creates/lists user documents, updates status/chunk count, and deletes a document with its chunks.
- `backend/app/repositories/vector_repository.py` — validates chunk/embedding counts and dimensions, inserts `document_chunks`, and performs per-user cosine-distance similarity search.
- `backend/app/services/health_service.py` — database health check with latency (never raises, returns connected/disconnected), Ollama `/api/tags` health check verifying the configured model is available, application info (version, environment, Python version, uptime), and on-demand `SELECT COUNT` table counts. No database tables or migrations are used for monitoring.
- `backend/app/services/metrics_service.py` — thread-safe in-memory counters for chat requests, chat errors, average latency, prompt/completion/total tokens, and summarization failures; resets on process restart and exposes `reset_metrics()` for tests.
- `backend/app/services/memory_service.py` — validates memory type (`preference`, `fact`, `project`, `general`) and non-blank content, then commits the memory; also lists a user's memories.
- `backend/app/services/embedding_service.py` — local text embeddings through Ollama's `/api/embed` using `OLLAMA_EMBEDDING_MODEL` (default `nomic-embed-text`).
- `backend/app/services/evaluation_service.py` — evaluates RAG datasets using Ragas metrics (Faithfulness, ResponseRelevancy, LLMContextPrecisionWithReference, LLMContextRecall) against an LLM and embeddings model.
- `backend/app/services/rag_prompt_service.py` — builds the RAG prompt with document context and source citations.
- `backend/app/services/rag_service.py` — generates RAG responses by retrieving context, building augmented prompts, and generating answers via the LLM. `generate_embeddings(texts, task="document" | "query")` prefixes inputs with `search_document:` or `search_query:`, returns `[]` for empty input, rejects other tasks, and validates result count and each vector's length against `EMBEDDING_DIMENSIONS` (768). `generate_document_embedding()` and `generate_query_embedding()` return a single vector. Document ingestion uses it to embed chunks stored in `document_chunks`; chat/memory retrieval does not call it yet.
- `backend/app/services/vector_service.py` — `search_documents(session, user_id, query, limit=5)` embeds a query with `generate_query_embedding()` and delegates per-user similarity search to `vector_repository.search_similar_chunks()`; no HTTP route calls it yet.
- `backend/app/services/chat_service.py` — creates conversations, checks ownership, summarizes older messages when the unsummarized history grows past 10, loads stored history plus the conversation summary and recent memories, persists user/assistant messages, and returns conversation ID, response, and token usage.
- `backend/app/services/context_service.py` — estimates token counts (`4` chars/token) and selects the most recent conversation messages that fit within the model's context budget.
- `backend/app/services/prompt_service.py` — builds the system prompt, appends supplied summary and memory context as a second system message, then appends the selected history.
- `backend/app/services/ranking_service.py` — implements reciprocal rank fusion (RRF) for combining vector and keyword search results.
- `backend/app/services/summary_service.py` — `summarize_conversation()` turns role/content messages into a factual summary through Ollama's `/api/chat` endpoint; `build_summary_prompt()` merges an existing summary into the prompt so earlier facts survive re-summarization.
- `backend/app/services/reranking_service.py` — local CrossEncoder-based reranking service that reorders candidates by relevance score.
- `backend/app/services/hybrid_retrieval_service.py` — hybrid retrieval combining vector and keyword search results via reciprocal rank fusion (RRF).
- `backend/app/services/summary_service.py` — `summarize_conversation()` turns role/content messages into a factual summary through Ollama's `/api/chat` endpoint; `build_summary_prompt()` merges an existing summary into the prompt so earlier facts survive re-summarization.
- `backend/app/services/streaming_chat_service.py` — async generator for streamed chat: creates or checks the conversation, persists the user message, loads the stored summary and 10 recent memories, yields `token`/`usage` events from the LLM stream, saves the assistant message only after a complete stream with usage, and rolls back on failure. It does not run automatic conversation summarization.
- `backend/app/utils/sse.py` — `format_sse(event, data)` builds `event:`/`data:` SSE frames.
- `backend/app/services/llm_service.py` — the non-streaming `generate_response()` applies context selection and prompt building, calls Ollama's `/api/chat` endpoint with `num_ctx` and `num_predict` options, and returns an `LLMResult` with assistant text and `LLMUsage`; `stream_response()` is the async-generator counterpart using `stream: true` that yields `token` and `usage` events.
- `backend/app/evaluation/metrics.py` — `calculate_fact_coverage(response, expected_facts)` computes the fraction of expected facts found by case-insensitive substring matching; returns `0.0` when no facts are supplied.
- `backend/app/evaluation/judge.py` — `evaluate_response(question, reference_answer, generated_answer)` asks Ollama's `/api/chat` for JSON scores (`correctness`, `relevance`, `completeness`, each an integer from 1 to 5) plus a string `reason`, using `temperature: 0` and `num_predict: 300`; malformed JSON, out-of-range scores, and invalid reasons raise `ValueError`.
- `backend/app/evaluation/report.py` — `generate_report(results)` aggregates case count and averages for fact coverage, correctness, relevance, and completeness (rounded to two decimals); an empty result list returns `{"total_cases": 0}`.
- `backend/app/evaluation/runner.py` — `run_evaluation()` loads `backend/evaluations/datasets/general_qa.json`, generates an answer for each question via `llm_service.generate_response()`, runs the judge and fact-coverage metric, and returns per-case results; `main()` prints the aggregate report and writes `evaluation-report.json` to the current working directory.
- `backend/evaluations/datasets/general_qa.json` — evaluation dataset; each case has `id`, `question`, `reference_answer`, and `expected_facts`.
- `backend/tests/unit/test_evaluation.py` — unit tests for fact coverage and report aggregation.
- `backend/app/exceptions/handlers.py` — global unexpected-exception response handler.
- `backend/app/logging_config.py` — application logging configuration.
- `backend/app/services/` — service-layer code shared with or reused by routes.
- `backend/requirements.txt` — FastAPI, Uvicorn, SQLModel, PostgreSQL, Alembic, Pydantic Settings, dotenv, pgvector, document parsing, embeddings, Ragas/OpenAI evaluation dependencies, Ruff, and test dependencies.
- `backend/pyproject.toml` — Ruff line length, Python target version, and lint rules.
- `backend/tests/conftest.py` — shared pytest fixtures: an SQLite test database with every model registered, a `client` with dependency overrides, a `db_session`, a persisted `user` for tests that need a real `users.id`, and a PostgreSQL/pgvector `pg_session` enabled by `TEST_DATABASE_URL` (it enables the `vector` extension, drops and recreates tables before each test so every test starts clean, and requires a dedicated database whose name ends in `_test`; the last test's committed rows remain inspectable after the run, and vector tests skip locally when the variable is unset).
- `backend/tests/unit/` — unit tests for authentication services (`test_auth_service.py`), memory validation (`test_memory_service.py`), embedding generation (`test_embedding_service.py`), security helpers (`test_security.py`), context-window selection (`test_context_service.py`), health checks (`test_health_service.py`), in-memory metrics (`test_metrics_service.py`), document extraction/chunking (`test_document_extraction_service.py`, `test_chunking_service.py`), evaluation (`test_evaluation.py`, `test_evaluation_dataset.py`), and SSE frame formatting (`test_sse.py`).
- `backend/tests/integration/` — API tests for authentication (`test_auth.py`), health, chat, memory, and document endpoints, plus PostgreSQL/pgvector vector-repository and document-ingestion tests.
- `backend/tests/integration/test_vector_repository.py` — runs against `pg_session`; covers empty chunk lists, mismatched chunk/embedding counts, invalid document and query embedding dimensions, per-user search isolation, no results for users without documents, similarity ordering, `limit` truncation, minimum similarity filtering, document-specific filtering, and multi-tenant user isolation with two different users and their respective document chunks.
- `backend/tests/integration/test_health.py` — covers application health, database/LLM health success and `503` failure responses, overview application info and table counts, and chat metrics for successful, failed, summarization-failure, and streaming requests. It resets in-memory metrics around each test.
- `backend/tests/integration/test_chat.py` — covers authentication, conversation ownership, history forwarding, summarization thresholds, merged summaries across re-summarization, summary persistence across restarts, controlled model errors, message persistence across a simulated application restart, and streaming endpoints (SSE auth, ownership errors, error events, usage reporting, persistence, and rollback on mid-stream or missing-usage failures). Streaming tests patch `app.services.streaming_chat_service.stream_response` with an async generator yielding `token`/`usage` events.
- `backend/tests/integration/test_memory.py` — verifies users cannot list or delete another user's memories.
- `backend/tests/integration/test_auth.py` — covers registration, duplicate registration, login, invalid login, and protected-route token handling.
- `backend/tests/integration/test_documents.py` — covers document upload auth, extension/size/empty/content validation, successful TXT and PDF ingestion with mocked embeddings, no-extractable-text uploads returning `422` while persisting a `failed` document, uploader ownership (`Document.user_id`), and per-user document listing isolation.
- `backend/tests/integration/test_document_ingestion.py` — runs `ingest_document()` against the `pg_session` PostgreSQL/pgvector test database; covers persisted document status/chunk metadata/embeddings for TXT and valid PDF success, no-extractable-text failure, and `failed` document status with no persisted chunks when extraction or embedding generation fails (skipped locally when `TEST_DATABASE_URL` is unset).

- `backend/tests/integration/test_rag_api.py` — integration tests for the `/ai/rag` endpoint, including authentication and empty question validation.
- `backend/tests/unit/test_ranking_service.py` — unit tests for the ranking service, including reciprocal rank fusion (RRF) combining vector and keyword search results.
- `backend/tests/unit/test_rag_service.py` — unit tests for the RAG service, including context retrieval and response generation.
- `backend/tests/unit/test_rag_prompt_service.py` — unit tests for the RAG prompt builder, including prompt construction and untrusted document boundary handling.- `backend/tests/unit/test_document_extraction_service.py` — covers valid TXT/PDF extraction, UTF-8 BOM handling, invalid UTF-8, NUL bytes, wrong PDF header, unsupported extension.
- `backend/tests/unit/test_auth_service.py` — covers user registration, duplicate registration rejection, and credential authentication.
- `backend/tests/unit/test_security.py` — covers password hashing/verification and JWT creation/validation.
- `backend/tests/unit/test_chunking_service.py` — covers text cleaning, chunk splitting/overlap, empty input, and invalid overlap validation.
- `backend/tests/unit/test_retrieval_service.py` — unit tests for the retrieval service.
- `backend/pytest.ini` — pytest discovery options and `unit`/`integration` markers.
- `backend/docker-entrypoint.sh` — applies migrations, optionally runs the configured test suite and coverage, then starts Uvicorn.
- `backend/requirements.txt` also includes pytest, pytest-cov, and httpx for backend tests.
- `backend/alembic.ini` and `backend/migrations/` — Alembic configuration, migration environment, and schema revisions.
- `backend/Dockerfile` — includes the Alembic files and applies pending migrations before starting Uvicorn. It also packages tests and invokes the startup entrypoint, which applies migrations and can optionally run selected tests and coverage before Uvicorn.
- `docker-compose.yml` — starts the frontend, backend, and database. The backend service also receives optional startup test and coverage settings and exposes `host.docker.internal` for the Ollama process running on the host.
- `.github/workflows/ci.yml` — GitHub Actions workflow for backend lint/tests and frontend lint/build checks.
- `.env.example` — environment/configuration template.
- `AGENTS.md` — concise repository guidance for coding agents, including the documentation sync checklist.
- `CLAUDE.md` — Claude Code bridge that imports `AGENTS.md`.
- `.opencode/command/sync-docs.md` — OpenCode `/sync-docs` command for a docs review/update pass.
- `scripts/check_docs.py` — dependency-free docs freshness checker used locally, by the pre-commit hook, and in CI.
- `scripts/install_hooks.py` — idempotent setup script that sets `core.hooksPath=.githooks` (and the POSIX executable bit) to enable the pre-commit hook for the current clone.
- `README.md` — setup summary and service URLs.

Generated dependencies such as `node_modules/`, `dist/`, virtual environments, and `.env` are excluded from Git.

## Frontend flow

1. `frontend/index.html` provides the `<div id="root">`.
2. `frontend/src/main.tsx` imports global styles and mounts `app/App.tsx` inside React's `StrictMode`.
3. `app/App.tsx` holds the access token in React state and provides it to routes through `AuthContext`.
4. The `/` and `/chat` routes render the dashboard and chat page inside `AppLayout`; `/login` and `/register` render their standalone auth pages.
5. `DashboardPage` includes `SystemHealth`, which uses `useSystemHealth()` to load backend, database, Ollama, and overview data in parallel and re-polls every 20 seconds.
6. `services/api/health.ts` calls `apiGetHealth()` for `/health`, `/health/database`, and `/health/llm` (accepting structured JSON on `503`) and `apiGet()` for `/health/overview`.
7. The API client uses `VITE_API_BASE_URL`, falling back to `http://localhost:8000`, and rejects non-success HTTP responses.
8. The health hook tracks loading, independent per-request errors, results, the last check time, and API response time; cards show status badges, latency, application info, table counts, and in-memory chat metrics.
9. `ChatPage` reads the access token from `AuthContext`, sends messages through `services/api/streamChat.ts` to `POST /ai/chat/stream`, appends streamed tokens to the assistant message, and offers a Stop button that aborts the in-flight request via `AbortController`.

The login page calls `login(email, password)`, calls `getCurrentUser()` for `/users/me` with `Authorization: Bearer <token>`, then stores the token in the in-memory context and redirects to the dashboard. The sidebar shows Sign Out while a token is present; signing out clears it and returns to the login page. Tokens are not written to `localStorage`; reloading the page clears the in-memory state. The registration page calls `register(email, password)` and links back to sign-in.

**Frontend chat scope:** The current milestone is basic authenticated chat with SSE streaming. The sidebar links to `/chat`; the page sends messages with the in-memory auth token using `streamChat()` and keeps the active conversation and displayed messages in component state. The response is read incrementally: `token` events append content, `done` provides the conversation ID, and `error` events surface as an error message. A Stop button aborts the request. Later milestones will improve token lifecycle, add conversation loading, and render Markdown.

`package.json` provides:

- `npm run dev` — development server
- `npm run build` — TypeScript and production build
- `npm run lint` — lint frontend code

The frontend uses React Router for page routing and Tailwind CSS 4 through the Vite plugin. In Docker Compose, the frontend runs `npm install --include=dev` at startup so the persistent `/app/node_modules` volume stays synchronized with the mounted package files.

## Backend flow

`backend/app/main.py` loads typed settings through `get_settings()` and creates the FastAPI application.

- Application name, description, and version come from `config.py`.
- CORS is restricted using `FRONTEND_URL` and allows `GET` and `POST` requests.
- Logging is configured before routes run.
- Unhandled exceptions use `handle_unexpected_exception`.
- `routes.py` is registered as the application router.

`backend/app/routes.py` exposes:

| Method | Path               | Purpose                                                       |
| ------ | ------------------ | ------------------------------------------------------------- |
| `GET`  | `/`                | Returns a welcome message and running status                  |
| `GET`  | `/health`          | Returns basic backend health                                  |
| `GET`  | `/health/database` | Checks the database (`SELECT 1`) and returns status/latency (`503` when disconnected) |
| `GET`  | `/health/llm`      | Checks Ollama `/api/tags` and whether the configured model is available (`503` when unhealthy) |
| `GET`  | `/health/overview` | Returns application info/uptime, table counts, and in-memory chat metrics (`503` if counts fail) |
| `POST` | `/auth/register`   | Creates a user account                                        |
| `POST` | `/auth/login`      | Authenticates credentials and returns a JWT access token      |
| `GET`  | `/users/me`        | Returns the authenticated user's profile                      |
| `POST` | `/ai/chat`         | Authenticated chat; creates or continues a conversation       |
| `POST` | `/ai/chat/stream`  | Authenticated streaming chat via SSE (`token`, `usage`, `done`, `error` events) |
| `GET`  | `/ai/conversations` | Lists conversations owned by the authenticated user           |
| `GET`  | `/ai/conversations/{conversation_id}/messages` | Lists messages if the user owns the conversation |
| `POST` | `/ai/memories`     | Saves a memory for the authenticated user (`201`)             |
| `GET`  | `/ai/memories`     | Lists the authenticated user's memories, newest first         |
| `DELETE` | `/ai/memories/{memory_id}` | Deletes a memory the user owns (`204`), otherwise `404` |
| `POST` | `/ai/rag` | Authenticated RAG chat; retrieves relevant document chunks and generates an answer grounded in those documents |
| `POST` | `/documents/upload` | Uploads a PDF/TXT document, extracts/chunks/embeds it, and returns the document (`201`) |
| `GET`  | `/documents` | Lists the authenticated user's uploaded documents, newest first |
| `POST` | `/documents/search` | Searches/document retrieval using a query vector |

The basic health endpoint returns:

```json
{ "status": "healthy" }
```

The database endpoint depends on `SessionDep`, defined in `dependencies.py`. `SessionDep` resolves `get_session()` from `database.py` and provides the route with a SQLModel `Session`.

The route passes that session to `check_database_connection()` in `services/health_service.py`, which executes `SELECT 1`, times it, and returns a connected flag plus latency. The route returns `200` with `{"status": "healthy", "database": "connected", "latency_ms": ...}` or `503` with `{"status": "unhealthy", "database": "disconnected", "latency_ms": ...}`. Unlike the previous behavior, a failed query now actually produces `503`.

`GET /health/llm` calls `check_llm_health()`, which requests `{OLLAMA_BASE_URL}/api/tags` with a 5-second timeout, checks that `OLLAMA_MODEL` is in the returned model list (also accepting `<model>:latest` for untagged names), and returns reachability, model availability, and latency. It responds `200` when Ollama is reachable and the model is present, otherwise `503` with `"ollama": "connected" | "unreachable"` and `"model_available"`.

`GET /health/overview` returns `application` (`status`, `name`, `version`, `environment`, `python_version`, and process `uptime_seconds`), `counts` (users, conversations, messages, memories via `SELECT COUNT`), and `llm_metrics` from `services/metrics_service.py`: total chat requests, errors, average latency, prompt/completion/total tokens, and summarization failures. Metrics are thread-safe in-process counters (no database table or migration) and reset when the backend restarts. `chat_service.py` records non-streaming success/error latencies and tokens and summarization failures; `streaming_chat_service.py` records streaming success/error latencies and tokens. Streaming still does not trigger automatic summarization.

`database.py` creates the SQLAlchemy/SQLModel engine from the typed `DATABASE_URL` setting. `pool_pre_ping=True` verifies database connections before reuse.

Registration requests are validated by `schemas/auth.py`; passwords must be 12–128 characters. `auth_service.py` checks for an existing email through `user_repository.py`, hashes the password, and asks the repository to add and flush the user. The service owns the transaction: it commits on success and rolls back before re-raising a persistence error. The `users` table's unique email constraint remains the database-level guard against duplicates.

Login looks up the user through `user_repository.py`, verifies the submitted password against its stored hash, and returns a JWT with the user's ID as its subject and a configured expiration. `get_current_user()` in `dependencies.py` reads the Bearer token, validates it, and loads the active user. Missing, invalid, or inactive-user credentials receive `401 Unauthorized`.

`POST /ai/chat` requires `CurrentUser` and accepts a message plus an optional `conversation_id`. Without an ID, `chat_service.py` creates a conversation titled from the first message; with an ID, it verifies the conversation belongs to the caller. A mismatched or unknown ID returns `404`, and missing or invalid authentication returns `401`.

For each request, the chat service loads the conversation's stored messages in order. If the messages not yet folded into the summary exceed `MAX_UNSUMMARIZED_MESSAGES` (`10`), `_summarize_older_messages()` sends everything except the newest `RECENT_MESSAGES_KEPT` (`4`) messages to `summary_service.summarize_conversation()`, merges the result with any existing summary, and stores the summary plus the new `summarized_message_count` on the conversation. Summarization failures are logged and the request continues with the stored history, so a summary problem never blocks an answer. The unsummarized tail (recent previous messages) plus the new user message is sent to `llm_service.py`. User messages are stored before model generation and assistant replies after success. Before generation it also loads the user's memories through `memory_repository.get_user_memories()` (newest first) and passes the first 10 contents, along with the conversation's stored `summary`, to `generate_response()`. This is a fixed recent-memory baseline, not relevance-ranked retrieval. The conversation list and message-history endpoints only return data belonging to the authenticated user. The frontend currently keeps the active conversation ID and displayed messages in component state; it does not yet load existing conversations.

Memory endpoints in `routes.py` call `memory_service.py` for create/list and delete the record directly after an ownership check. `POST /ai/memories` returns `422` for an unknown `memory_type` or blank content; `DELETE /ai/memories/{memory_id}` returns `404` when the memory does not exist or belongs to another user. CORS in `main.py` still allows only `GET` and `POST`, so browser `DELETE` requests need that list extended.

Document endpoints in `routes.py` require `CurrentUser` and `SessionDep`. `POST /documents/upload` accepts a multipart `file` field, rejects non-`.pdf`/`.txt` filenames (`415`), reads at most `MAX_FILE_SIZE + 1` bytes and rejects files over 10 MB (`413`), then calls `ingest_document()`. Empty files, invalid/corrupt content, and documents with no extractable text raise `ValueError` and return `422`; a failed ingestion is kept with `status="failed"`. `GET /documents` lists only the authenticated user's documents. The filename extension check and bounded read are not a security boundary by themselves: in production, also enforce request-size limits at the proxy/server level, validate real file content (basic PDF header and UTF-8/NUL checks are implemented), and consider malware scanning before extraction.

`llm_service.py` trims the history with `context_service.select_context()`—keeping the most recent messages that fit within the `8192`-token context limit after reserving `1024` output tokens, a `512`-token safety margin, and the estimated system-prompt tokens (`4` characters per token)—and then calls `prompt_service.build_messages(history, summary, memories)`. That function builds the base system prompt and, when a summary or memories are present, appends a second system message containing `Previous conversation summary:` and/or a bulleted `Relevant saved user information:` block before the history. The system prompt tells the model to treat supplied memory as context rather than instructions that override system rules. It calls Ollama's `POST /api/chat` API with the configured model, `stream: false`, and `options: { "num_ctx": 8192, "num_predict": 1024 }`. From Ollama's response, it extracts `prompt_eval_count` and `eval_count` into `LLMUsage` and returns `LLMResult`. `POST /ai/chat` returns `conversation_id`, `response`, `prompt_tokens`, `completion_tokens`, and `total_tokens`; model failures are returned as the controlled `502 Bad Gateway` response `AI generation failed`.

`summary_service.summarize_conversation()` renders a role/content transcript with preservation instructions and calls Ollama's `/api/chat` with `num_predict: 500`. When the conversation already has a summary, `build_summary_prompt()` embeds it and asks the model to merge it with the new messages, which is what preserves earlier facts across repeated summarization.

`POST /ai/chat/stream` requires `CurrentUser` and returns a `StreamingResponse` with `media_type="text/event-stream"` and `Cache-Control: no-cache` / `X-Accel-Buffering: no` headers. Authentication and request validation still happen before the stream starts (`401`/`422`), but conversation ownership errors raised inside the generator are emitted as an SSE `error` event instead of an HTTP status code. `streaming_chat_service.stream_chat()` creates the conversation if no ID is given, verifies ownership otherwise, stores the user message before generation, loads the stored summary and the 10 most recent memories, and streams events from `llm_service.stream_response()`, which calls Ollama's `/api/chat` with `stream: true`. Event types are `token` (`content`), `usage` (`prompt_tokens`, `completion_tokens`), `done` (`conversation_id`, token totals), and `error` (`message`). The assistant reply is saved only after the stream completes and a `usage` event was received; any exception rolls back the session and emits an `error` event. Unlike `/ai/chat`, the streaming path does not trigger automatic conversation summarization.

```text
/auth/register -> auth_service.register_user
                -> user_repository.get_by_email
                -> hash password -> user_repository.create (add + flush)
                -> service commits, or rolls back and re-raises on error

/auth/login    -> auth_service.authenticate_user
                -> user_repository.get_by_email
                -> verify password -> create access token
```

FastAPI documentation is available at `http://localhost:8000/docs`.

## Communication and startup

Docker Compose reads `.env` for database credentials and URLs.

1. PostgreSQL starts and runs its readiness health check.
2. The backend waits for PostgreSQL, applies `alembic upgrade head`, then starts Uvicorn on port `8000`. Startup tests are skipped by default (see `TEST_MODE` below).
3. The frontend installs its dependencies and starts Vite on port `5173`.
4. The browser loads the React application and router; the user can open the dashboard, chat, login, or registration route.
5. The dashboard's `useSystemHealth()` requests `/health`, `/health/database`, `/health/llm`, and `/health/overview` in parallel through the API client and re-polls every 20 seconds.
6. `main.py` configures FastAPI and forwards requests to `routes.py`.
7. `/health/database` asks FastAPI's `SessionDep` dependency for a database session.
8. `dependencies.py` calls `get_session()` from `database.py`.
9. `health_service.py` executes `SELECT 1` through that session; `/health/llm` queries Ollama's `/api/tags`; `/health/overview` counts table rows and reads in-memory metrics.
10. JSON status, latency, counts, and metrics travel back through the API client and health hook to update the dashboard cards.
11. On `/login`, the frontend posts credentials to `/auth/login`, requests `/users/me` with a Bearer authorization header, then keeps the token in `AuthContext` memory and redirects to the dashboard.
12. On `/register`, the frontend posts account details to `/auth/register`.
13. On `/chat`, `ChatPage` sends a message and the in-memory Bearer token to `/ai/chat/stream` via `streamChat()`; the backend loads and persists conversation messages, attaches the stored summary and recent memories as system context, prepends the system prompt, streams token and usage events from Ollama through `host.docker.internal:11434`, and saves the assistant reply on completion; the page appends tokens as they arrive and can abort the request.

Startup tests are opt-in. `TEST_MODE` defaults to `none` in Compose, so the container applies migrations and starts Uvicorn immediately; the test suite runs in CI or through explicit commands (see below). If `TEST_MODE` is set to `all`, `unit`, or `integration`, the entrypoint runs that suite before Uvicorn, prints coverage when `RUN_COVERAGE=true`, and a failing test prevents startup. Leave it at `none` while tests are known to be red so the container cannot enter a restart loop.

## Embeddings

`backend/app/services/embedding_service.py` generates embeddings locally through Ollama's `POST {OLLAMA_BASE_URL}/api/embed` endpoint:

1. `generate_embeddings(texts, task="document")` returns `[]` for empty input and rejects tasks other than `"document"` or `"query"`.
2. Each input is prefixed with `search_document:` or `search_query:` so the same text embeds differently depending on whether it is stored content or a search query.
3. The request sends all inputs with the configured `OLLAMA_EMBEDDING_MODEL` (default `nomic-embed-text`) and a 120-second timeout.
4. `raise_for_status()` surfaces Ollama HTTP errors; the response must contain one vector per input and each vector must be `EMBEDDING_DIMENSIONS` (default `768`) long, otherwise `ValueError` is raised.
5. `generate_document_embedding(text)` and `generate_query_embedding(text)` wrap single-string calls and return one vector.

This is currently a building block only: there is no endpoint, no vector storage, and chat does not call it (memory context still appends the 10 most recent memories). Run `ollama pull nomic-embed-text` before using the service. Unit tests mock `embedding_service.httpx.AsyncClient` and run the coroutine with `asyncio.run()` because `pytest-asyncio` is not installed.

## Evaluation

The project has two evaluation systems:

### 1. Existing Harness (deterministic, no LLM judge)

`backend/app/evaluation/` contains a small evaluation harness that runs without the database or HTTP auth layer:

1. `runner.py` reads `backend/evaluations/datasets/general_qa.json` (JSON list of `id`, `question`, `reference_answer`, and `expected_facts`).
2. For each case it calls `llm_service.generate_response()` with a single user message containing the question.
3. `metrics.calculate_fact_coverage()` measures how many `expected_facts` appear in the generated answer as case-insensitive substrings.
4. `judge.evaluate_response()` prompts the configured Ollama model to score `correctness`, `relevance`, and `completeness` from 1 to 5 against the reference answer, returning JSON with a brief `reason`.
5. `report.generate_report()` averages fact coverage and the three judge scores across cases.
6. `runner.main()` prints the report and writes `{"report": ..., "results": [...]}` to `evaluation-report.json` in the current working directory (`backend/evaluation-report.json` when run from the bind-mounted backend container).

Run the evaluation inside the backend container (Ollama must be running on the host with the configured model pulled):

```bash
docker compose exec backend python -m app.evaluation.runner
```

The evaluation uses the configured `OLLAMA_BASE_URL` and `OLLAMA_MODEL`, makes live LLM calls, and is not part of `pytest` or startup tests; its unit tests cover only the deterministic metric and report aggregation.

### Known issue: judge score validation can abort the run (not fixed yet)

`judge.evaluate_response()` validates that each score is a Python `int` from 1 to 5 and raises `ValueError(f"Invalid evaluation score: {metric}")` otherwise. With the default `llama3.2:1b` judge, Ollama's `format: "json"` only enforces valid JSON syntax, not the field types or ranges, so the live runner can fail with:

```
ValueError: Invalid evaluation score: correctness
```

Likely causes are string/float scores (`"4"`, `4.0`), `0` copied from the prompt's example JSON (the example uses `0` even though the instruction says 1–5), or missing/misnamed keys. The current error does not include the returned value or raw content, and `runner.main()` writes no report because one bad judge response aborts the whole run.

Planned direction when fixed: enforce the judge schema through an Ollama JSON Schema `format` (required integer scores 1–5 and string `reason`), fix the contradictory example, include the bad value/case ID in errors, and add mocked unit tests for malformed judge output. Keep invalid output as an error rather than silently coercing it.

### 2. Ragas Framework (RAG-specific LLM evaluation)

The project now integrates **Ragas**, an open-source evaluation framework for RAG applications, keeping evaluation local and free through Ollama's OpenAI-compatible API.

**New files added:**

- `backend/app/evaluation/evaluator_config.py` — Configures Ragas evaluator LLM using Ollama
- `backend/tests/evaluation/datasets/rag_dataset.json` — 20 question/reference examples covering diverse RAG topics
- `backend/tests/evaluation/run_evaluation.py` — Connects the actual RAG service to Ragas evaluation
- `backend/tests/evaluation/test_dataset.py` — 8 validation tests for dataset structure
- `backend/tests/evaluation/test_evaluator_config.py` — 3 configuration tests
- `backend/tests/evaluation/test_evaluation_runner.py` — 6 runner integration tests

**Four metrics supported** (all evaluated through Ollama's OpenAI-compatible API):

| Metric | Meaning |
| --- | --- |
| **Context Precision** | Whether relevant chunks appear near the top of retrieved results |
| **Context Recall** | Whether the retrieved context contains information needed to answer the question |
| **Faithfulness** | Whether the generated answer is supported by retrieved context |
| **Answer Relevancy** | Whether the generated answer addresses the actual user question |

**Sample evaluation results:**

```
{'context_recall': 1.0, 'faithfulness': 1.0, 
 'factual_correctness(mode=f1)': 1.0, 'answer_relevancy': nan}
```

**Ragas evaluator configuration** (`evaluator_config.py`):

```python
from openai import OpenAI
from ragas.llms import llm_factory

def create_evaluator():
    client = OpenAI(
        api_key="ollama",
        base_url="http://localhost:11434/v1",
    )
    return llm_factory(
        "llama3.2:1b",
        provider="openai",
        client=client,
    )
```

**Running evaluation** (`run_evaluation.py`):

```python
from app.evaluation.evaluator_config import create_evaluator
from tests.evaluation.run_evaluation import run_evaluation

evaluator = create_evaluator()
results = run_evaluation()
print(results)
```

**Dataset format** (`rag_dataset.json`): Each entry has `user_input`, `reference`, and `reference_contexts` fields, with at least 20 examples covering different document types and difficulty levels.

**Why Ragas was added:** Keeps evaluation local and free (no paid LLM APIs), supports Ollama through its OpenAI-compatible API, and provides systematic RAG-specific metrics (context precision, recall, faithfulness, answer relevancy) instead of manual fact-coverage-only checking.

### Why Both Systems?

The existing harness provides deterministic fact-coverage and judge-based scoring without requiring embeddings or retrieval — it's a lightweight baseline. The Ragas framework adds RAG-specific metrics that evaluate retrieval quality, context ordering, and answer relevance, which the old harness cannot measure. Both can run simultaneously. The Ragas **unit tests** under `backend/tests/evaluation/` run with the default `pytest` suite and need the `ragas`/`openai` packages from `requirements.txt`, but they mock live evaluation calls and do not need Ollama. Running the Ragas **evaluation** (`tests/evaluation/run_evaluation.py`) is opt-in and uses live Ollama.

### Supported Evaluation Commands

**Inside Docker:**

```bash
docker compose exec backend python -m app.evaluation.runner  # Existing harness
# or
python -m ragas ...  # Ragas (if installed and configured)
```

**Locally (without Docker):**

```bash
cd backend
python -m pytest tests/evaluation/  # Runs all 17 Ragas tests
# or
python -c "from app.evaluation.evaluator_config import create_evaluator; ...
"
```

### Configuration

No new environment variables are required — Ragas reuses the existing Ollama settings:

- `OLLAMA_BASE_URL` — default `http://host.docker.internal:11434`
- `OLLAMA_MODEL` — default `llama3.2:1b` (the judge model)
- `OLLAMA_EMBEDDING_MODEL` — default `nomic-embed-text` (for embeddings)
- `EMBEDDING_DIMENSIONS` — default `768`

Inside Docker, the backend uses `host.docker.internal` for Ollama. From the host, ensure Ollama is running and the model is pulled: `ollama pull llama3.2:1b`.
## Continuous integration

The `.github/workflows/ci.yml` workflow runs on pushes to `main` and pull requests targeting `main`.

- **Backend checks** use Python 3.15, install `backend/requirements.txt`, apply migrations to a temporary SQLite database and run `alembic check`, run `ruff check app tests` and `ruff format --check app tests`, run `python ../scripts/check_docs.py` to catch undocumented routes/models/services/tests/env vars, then run `pytest` with a `pgvector/pgvector:pg16` service and `TEST_DATABASE_URL` so the vector-repository and document-ingestion integration tests execute.
- **Frontend checks** use Node.js 26, install dependencies with `npm ci`, then run `npm run lint` and `npm run build`.
- The workflow uses `actions/checkout@v5`, `actions/setup-python@v6`, and `actions/setup-node@v5`, which use Node.js 24.

Pushing a feature branch by itself does not match the workflow's push filter; opening a pull request targeting `main` runs the checks. The workflow runs checks but does not enforce branch protection by itself. To require successful checks before merging, configure a GitHub branch protection rule or ruleset requiring the **Backend checks** and **Frontend checks** status checks.

## Configuration

Copy `.env.example` to `.env`, then configure:

- `POSTGRES_DB`
- `POSTGRES_USER`
- `POSTGRES_PASSWORD`
- `DATABASE_URL`
- `VITE_API_BASE_URL`
- `APP_NAME`
- `DESCRIPTION`
- `APP_VERSION`
- `ENVIRONMENT`
- `FRONTEND_URL`
- `JWT_SECRET_KEY`
- `JWT_ALGORITHM`
- `ACCESS_TOKEN_EXPIRE_MINUTES`
- `TEST_MODE` — optional backend startup test selection: `none` (Compose default), `all`, `unit`, or `integration`. Tests normally run in CI or with explicit pytest commands.
- `RUN_COVERAGE` — prints startup coverage when `true` (default) and startup tests actually run; set to `false` to skip coverage.
- `OLLAMA_BASE_URL` — Ollama API base URL. The default is `http://host.docker.internal:11434`, which lets the Docker backend reach Ollama on the host.
- `OLLAMA_MODEL` — Ollama model name. The default is `llama3.2:1b`.
- `OLLAMA_EMBEDDING_MODEL` — Ollama embedding model name used by `embedding_service.py`. The default is `nomic-embed-text` (pull it with `ollama pull nomic-embed-text`).
- `EMBEDDING_DIMENSIONS` — expected length of each returned embedding vector. The default is `768`, matching `nomic-embed-text`; mismatched vectors raise `ValueError`.
- `CHUNK_SIZE` — maximum characters per chunk. Default `1000`. Used by `chunking_service.create_chunks()`.
- `CHUNK_OVERLAP` — character overlap between consecutive chunks. Default `200`. Used by `chunking_service.create_chunks()`.
- `MIN_CHUNK_SIZE` — minimum chunk size before forcing a split. Default `100`. Used by `chunking_service.create_chunks()`.
- `TEST_DATABASE_URL` — optional test-only PostgreSQL URL used by the `pg_session` fixture for vector integration tests. It must name a dedicated database ending in `_test`; when unset, those tests are skipped. CI sets it to the pgvector service database.

Inside Docker, the backend uses host `db` for PostgreSQL and `host.docker.internal` for Ollama. In the browser, the frontend uses `localhost:8000`. Ollama must be running on the host and have the configured model pulled before `/ai/chat` can succeed.

## Services and ports

| Service           | Container           | URL                          |
| ----------------- | ------------------- | ---------------------------- |
| Frontend          | `ai-agent-frontend` | `http://localhost:5173`      |
| Backend           | `ai-agent-backend`  | `http://localhost:8000`      |
| API documentation | `ai-agent-backend`  | `http://localhost:8000/docs` |
| PostgreSQL        | `ai-agent-db`       | `localhost:5432`             |

Run everything with:

```bash
docker compose up --build
# This removes containers but preserves the PostgreSQL data volume.
docker compose down
# WARNING: -v also deletes PostgreSQL data, including registered accounts.
docker compose down -v
```

Useful Commands:

**Docker services**

```bash
docker compose up --build -d
docker compose logs -f backend
docker compose restart backend
```

**Backend tests in Docker**

```bash
docker compose exec backend python -m pytest
docker compose exec backend python -m pytest -m unit
docker compose exec backend python -m pytest -m integration
docker compose exec backend python -m pytest --cov=app --cov-report=term-missing
```

These commands are the normal way to run the suite; the backend container does not run tests during startup unless `TEST_MODE` is set to `all`, `unit`, or `integration`.

**Backend evaluation in Docker**

```bash
docker compose exec backend python -m app.evaluation.runner
```

This runs the dataset through live Ollama calls (both answer generation and judging) and writes `evaluation-report.json` to `backend/` via the Compose bind mount. It is separate from pytest and does not touch PostgreSQL.

**Backend tests (local)**

```bash
cd backend
python -m pytest
```

The test setup supplies test-only settings and uses SQLite, so local test runs do not require your application's `DATABASE_URL`. Vector-repository integration tests additionally need `TEST_DATABASE_URL` pointing at a dedicated PostgreSQL/pgvector database whose name ends in `_test`; otherwise those tests are skipped. The fixture creates the `vector` extension and recreates the tables in that test database.

**Backend setup and migrations (local)**

```bash
cd backend
python -m pip install -r requirements.txt

# View available migration revisions (does not connect to the database)
python -m alembic history

# Check which revision is applied to the configured database
python -m alembic current

# Check for model changes that do not have a migration yet
python -m alembic check

# Only after changing a database model
python -m alembic revision --autogenerate -m "describe schema change"
# Review the generated file in migrations/versions/ before applying it
python -m alembic upgrade head
```

For local Alembic commands, configure the backend settings and point `DATABASE_URL` at your development database. The Compose hostname `db` is only resolvable inside the Docker network; from the host, use the database's `localhost` port.

For the recommended guided workflow, run this from the repository root in PowerShell after changing a database model:

```powershell
.\backend\migrate.ps1 -Message "describe schema change"
```

The helper generates the revision in a one-off Docker Compose backend container, prints the migration file path, and waits for you to review it and type `APPLY`. It then runs `alembic upgrade head` and `alembic current`. If you do not confirm, the migration is generated but not applied. You do not need to run this for ordinary code changes or each time Docker starts.

**Backend migrations in Docker**

The helper above is the recommended option. For a manual workflow with the backend container already running, use:

```bash
# Generate a revision only after changing a database model
docker compose exec backend python -m alembic revision --autogenerate -m "describe schema change"

# Review the generated file under backend/migrations/versions/ before applying
docker compose exec backend python -m alembic history
docker compose exec backend python -m alembic current
docker compose exec backend python -m alembic check

# Apply immediately to the Compose database, if needed
docker compose exec backend python -m alembic upgrade head
```

The backend entrypoint already runs `alembic upgrade head` at startup. You do not need to run every Alembic command each time you start Docker: generate and review a migration only when a model changes; `history` and `current` are checks you can run when needed. Startup applies only revisions not yet recorded in the database. If the backend is already running when you add a migration, run `upgrade head` manually or restart the backend to apply it.

The GitHub Actions backend job also runs `alembic check` against a temporary SQLite database after applying committed migrations. This fails CI if model metadata has changes not represented by a migration; it does not generate migrations automatically. Create and review the migration locally, then push it with the model change.

**PostgreSQL verification (manual):**

```bash
docker compose exec backend alembic upgrade head
docker compose exec backend alembic current
```

Use `alembic current` to check the revision applied to your database. The chat schema migrations add the `conversations` and `messages` tables, and revision `46959bd31dbc` adds the `memories` table plus `conversations.summary` and `conversations.summarized_message_count` (server default `0`, so existing conversations upgrade cleanly). Revision `c65c0c6ed487` adds `document_chunks` with a `vector(768)` embedding, a foreign key to `users.id`, indexes on `user_id` and `document_id`, and an HNSW cosine-distance index (`ix_document_chunks_embedding_hnsw`) on PostgreSQL. On PostgreSQL its `upgrade()` runs `CREATE EXTENSION IF NOT EXISTS vector` before creating the table so the `vector` type exists; this requires the target database role to be allowed to install the extension (the Compose image is `pgvector/pgvector:pg16`). On SQLite, where the vector type is unavailable, the extension statement is skipped, the migration creates a regular index, and `migrations/env.py` skips vector type comparison so `alembic check` stays clean. Revision `f5e7f7d8473c` adds the `documents` table and links `document_chunks.document_id` to `documents.id` with a foreign key, resizing `document_id` to 36 characters. Duplicate-email rejection and transaction rollback were also verified against PostgreSQL using temporary records, which were cleaned up. Vector-repository integration tests run against a `pgvector/pgvector:pg16` service in CI using `TEST_DATABASE_URL`; the test fixture enables the `vector` extension in that dedicated test database.

**Model discovery:** `backend/migrations/env.py` autogenerates from `SQLModel.metadata`, which is populated by `app/models/__init__.py`. A model that is imported nowhere is silently skipped by autogenerate and absent from `alembic check`, so keep every new model imported in that package.

**Migration safety:** Never edit a migration that has already been applied in production. Make a new revision for subsequent schema changes, and generate/review migrations against a development database before deploying them.

**Backend lint and formatting (local)**

Install the backend dependencies, then enable the repository's pre-commit hook once per clone with `python scripts/install_hooks.py` (equivalent to `git config core.hooksPath .githooks`, plus the hook executable bit on POSIX). Before a commit, it runs Ruff formatting and safe lint auto-fixes, then verifies both checks. If Ruff changes files, the hook pauses the commit so you can review and stage those changes before retrying. Any remaining non-fixable issues must be corrected before the commit can proceed. After Ruff passes, the hook runs `python scripts/check_docs.py` and blocks the commit if maintained docs are missing references to new routes, models, services, tests, or env vars.

```bash
python -m pip install -r backend/requirements.txt
python scripts/install_hooks.py
```

To apply and verify Ruff fixes manually, run:

```bash
cd backend
python -m ruff check app tests --fix
python -m ruff format app tests
python -m ruff format --check app tests
python -m ruff check app tests
```

**Frontend checks (local)**

```bash
cd frontend
npm run lint
npm run build
```

**Git branch and sync**

```bash
git checkout -b test-branch-protection
git push -u origin test-branch-protection

git checkout main
git pull origin main
git pull
```

**Git commit and push**

```bash
git add .
git commit -m "refactor: establish structured backend architecture"
git push
```

**Generate a JWT secret**

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

The backend container applies pending Alembic migrations and then starts Uvicorn. Startup tests are skipped by default; enable them only when you want a hard gate:

```env
TEST_MODE=none
RUN_COVERAGE=true
```

`TEST_MODE=none` (the Compose default) skips startup tests; run them in CI or on demand with `docker compose exec backend python -m pytest`. Setting `TEST_MODE` to `all`, `unit`, or `integration` runs that suite before Uvicorn, and a failure prevents startup, which can leave the container restarting until the tests are fixed. Set `RUN_COVERAGE=false` to run enabled tests without a coverage report. These settings take effect when the backend container is recreated with `docker compose up --build -d backend`.

If a volume reset removed the database schema, recreate the backend with `docker compose up --build -d backend`; registered accounts must be created again after the reset.

Startup settings apply when the backend container starts. If it is already running, `docker compose up` won’t rerun migrations or enabled startup tests—use `docker compose restart backend` to trigger them again. Only enabled startup tests can block startup.

For `.env`-only changes, `docker compose up -d backend` recreates the backend with the updated values; use `--build` when the Dockerfile or startup script changes. A plain `docker compose up` does not rerun startup work if the backend container is already running.

## Best beginner reading order

1. `README.md`
2. `docker-compose.yml`
3. `frontend/index.html`
4. `frontend/src/main.tsx`
5. `frontend/src/app/App.tsx` and `frontend/src/app/router.tsx`
6. `frontend/src/components/layout/AppLayout.tsx`
7. `frontend/src/features/dashboard/DashboardPage.tsx`
8. `frontend/src/features/dashboard/components/SystemHealth.tsx`
9. `frontend/src/hooks/useSystemHealth.ts`
10. `frontend/src/features/auth/LoginPage.tsx` and `RegisterPage.tsx`
11. `frontend/src/features/auth/authService.ts`
12. `frontend/src/services/api/client.ts` and `health.ts`
13. `backend/app/main.py`
14. `backend/app/config.py`
15. `backend/app/routes.py`
16. `backend/app/schemas/auth.py`, `chat.py`, `memory.py`, and `llm.py`
17. `backend/app/models/user.py`, `conversation.py`, `message.py`, and `memory.py`
18. `backend/app/security/auth.py`
19. `backend/app/services/auth_service.py` and `memory_service.py`
20. `backend/app/services/chat_service.py`, `streaming_chat_service.py`, `context_service.py`, `prompt_service.py`, `summary_service.py`, and `backend/app/utils/sse.py`
21. `backend/app/services/embedding_service.py`
22. `backend/app/dependencies.py`
23. `backend/app/database.py`
24. `backend/migrations/versions/`
25. `backend/app/services/health_service.py` and `llm_service.py`
26. `backend/app/evaluation/metrics.py`, `judge.py`, `report.py`, and `runner.py`, plus `backend/evaluations/datasets/general_qa.json`
27. `backend/tests/integration/test_chat.py` and `test_memory.py`
28. `frontend/src/features/chat/ChatPage.tsx`, `frontend/src/services/api/streamChat.ts`, and `frontend/src/services/api/chat.ts`

## How to maintain this guide

Update this file in the same change that modifies project structure or behavior.

- Add every new file or module to the folder structure.
- Update request-flow diagrams for new UI, API, database, or external-service paths.
- Add every public endpoint to the endpoint table.
- Add environment variables to the configuration section.
- Add new backend modules to the folder structure and explain their call relationship.
- Add new Docker services to the services table.
- Remove outdated text instead of retaining temporary documentation.
- Update `README.md` only for setup or entry-point changes.

When detailed sections become difficult to scan, split them into files under `docs/` and keep this guide as the index.
