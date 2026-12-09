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

The project is at the application-foundation stage. User authentication, persistent login through rotating refresh tokens, and basic authenticated chat are implemented. The chat supports sending messages in the active conversation; conversation loading, Markdown rendering, and streaming remain future milestones. Prompt templates and context management are also not implemented yet.

Today's implementation is the first working version, not the final production architecture. The following improvements are future work:

| Current implementation | Future improvement |
| --- | --- |
| Entire history sent to the LLM | Token-based context management |
| Basic system prompt | Versioned prompt templates |
| Synchronous response | Streaming responses |
| Local Ollama | Pluggable model providers |
| Basic error handling | Retry, timeout, and observability policies |
| Basic chat UI | Full conversation management |

**Context-window limitation:** The current conversation-history query has no token budget. Long conversations can eventually exceed the model's context window. Address this in the token and context-management milestone.

## Folder structure

- `frontend/` — React + TypeScript user interface.
- `frontend/src/main.tsx` — imports global styles and mounts the React application in `StrictMode`.
- `frontend/src/app/App.tsx` — composes the authentication provider, session gate, and React Router.
- `frontend/src/app/router.tsx` — maps the dashboard and chat routes to the application layout, with standalone login and registration routes.
- `frontend/src/components/layout/` — shared application shell: header, sidebar, and nested route outlet.
- `frontend/src/components/ui/` — reusable UI primitives such as cards and status badges.
- `frontend/src/features/auth/` — login and registration pages plus authentication API calls.
- `frontend/src/features/auth/authContext.ts` — authentication context contract and `useAuth()` hook.
- `frontend/src/features/auth/AuthProvider.tsx` — owns access-token state, session restoration, refresh coordination, and sign-in/sign-out operations.
- `frontend/src/features/auth/SessionGate.tsx` — displays session-restoration loading and retry states before rendering the application.
- `frontend/src/features/auth/authService.ts` — credentialed login, refresh, logout, registration, and authenticated profile requests.
- `frontend/src/features/dashboard/` — dashboard page and system-health presentation.
- `frontend/src/features/chat/` — basic authenticated chat page.
- `frontend/src/hooks/useSystemHealth.ts` — loads and tracks backend and database health state.
- `frontend/src/services/api/` — shared API client and health endpoint functions.
- `frontend/src/services/api/authenticatedFetch.ts` — retries a protected API request once after refreshing an expired access token.
- `frontend/src/services/api/chat.ts` — sends authenticated messages to the chat endpoint.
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
- `backend/app/models/conversation.py` and `backend/app/models/message.py` — persistent conversation ownership and ordered chat messages.
- `backend/app/models/refresh_session.py` — hashed refresh-token sessions with expiry, revocation, and token-family tracking.
- `backend/app/schemas/auth.py` — Pydantic request and response schemas for registration and login.
- `backend/app/schemas/chat.py` — chat request and response schemas, including conversation and message responses.
- `backend/app/security/auth.py` — password hashing/verification and JWT creation/decoding.
- `backend/app/services/auth_service.py` — user registration and credential authentication logic.
- `backend/app/services/refresh_token_service.py` — refresh-token creation, rotation, replay detection, and family revocation.
- `backend/app/repositories/` — database access operations used by backend services.
- `backend/app/repositories/user_repository.py` — user lookup by email or ID and user creation; it flushes changes but leaves transaction control to the service.
- `backend/app/services/health_service.py` — database health-check business logic.
- `backend/app/services/chat_service.py` — creates conversations, checks ownership, loads full history, and persists user/assistant messages.
- `backend/app/services/prompt_service.py` — prepends the current system prompt to the message history sent to the model.
- `backend/app/services/llm_service.py` — sends structured messages to Ollama's `/api/chat` endpoint and returns the assistant text.
- `backend/app/exceptions/handlers.py` — global unexpected-exception response handler.
- `backend/app/logging_config.py` — application logging configuration.
- `backend/app/services/` — service-layer code shared with or reused by routes.
- `backend/requirements.txt` — FastAPI, Uvicorn, SQLModel, PostgreSQL, Alembic, Pydantic Settings, dotenv, Ruff, and test dependencies.
- `backend/pyproject.toml` — Ruff line length, Python target version, and lint rules.
- `backend/tests/conftest.py` — shared pytest fixtures, including an SQLite test database and FastAPI dependency overrides.
- `backend/tests/unit/` — unit tests for authentication services and security helpers.
- `backend/tests/integration/` — API tests for authentication, health, and chat endpoints.
- `backend/tests/integration/test_chat.py` — covers authentication, conversation ownership, history forwarding, controlled model errors, and persistence across a simulated application restart.
- `backend/pytest.ini` — pytest discovery options and `unit`/`integration` markers.
- `backend/docker-entrypoint.sh` — applies migrations, runs the configured test suite and optional coverage, then starts Uvicorn.
- `backend/requirements.txt` also includes pytest, pytest-cov, and httpx for backend tests.
- `backend/alembic.ini` and `backend/migrations/` — Alembic configuration, migration environment, and schema revisions.
- `backend/Dockerfile` — includes the Alembic files and applies pending migrations before starting Uvicorn. It also packages tests and invokes the startup entrypoint, which runs selected tests and optional coverage before Uvicorn.
- `docker-compose.yml` — starts the frontend, backend, and database. The backend service also receives test and coverage options and exposes `host.docker.internal` for the Ollama process running on the host.
- `.github/workflows/ci.yml` — GitHub Actions workflow for backend lint/tests and frontend lint/build checks.
- `.env.example` — environment/configuration template.
- `README.md` — setup summary and service URLs.

Generated dependencies such as `node_modules/`, `dist/`, virtual environments, and `.env` are excluded from Git.

## Frontend flow

1. `frontend/index.html` provides the `<div id="root">`.
2. `frontend/src/main.tsx` imports global styles and mounts `app/App.tsx` inside React's `StrictMode`.
3. `app/App.tsx` composes `AuthProvider`, `SessionGate`, and the router. `AuthProvider` restores the session on startup, owns the in-memory access token, and provides auth operations through `AuthContext`.
4. `SessionGate` displays the restoration loading or retry state and renders the router once restoration completes.
5. The `/` and `/chat` routes render the dashboard and chat page inside `AppLayout`; `/login` and `/register` render their standalone auth pages.
6. `DashboardPage` includes `SystemHealth`, which uses `useSystemHealth()` to load application and database status in parallel.
7. `services/api/health.ts` calls `apiGet()` for `/health` and `/health/database`.
8. The API client uses `VITE_API_BASE_URL`, falling back to `http://localhost:8000`, and rejects non-success HTTP responses.
9. The health hook tracks loading, results, and errors; successful results are rendered as status badges.
10. `ChatPage` reads the access token from `AuthContext`, sends messages through `services/api/chat.ts`, and displays replies for the active conversation.

The login page calls `login(email, password)`, calls `getCurrentUser()` for `/users/me` with `Authorization: Bearer <token>`, then stores the short-lived access token in React memory and redirects to the dashboard. Login also sets an HttpOnly refresh-token cookie; the opaque refresh token itself is stored in the database only as a SHA-256 hash. On page load, `AuthProvider` calls `/auth/refresh` with credentials to restore the access token; `SessionGate` waits for that result before displaying routes. The frontend keeps the access token out of `localStorage`. Protected requests use `authenticatedFetch`, which refreshes and retries once after a `401`. Signing out calls `/auth/logout` to revoke the token family and clear the cookie. The registration page calls `register(email, password)` and links back to sign-in.

**Frontend chat scope:** The current milestone is basic authenticated chat. The sidebar links to `/chat`; the page sends messages with the in-memory access token and keeps the active conversation and displayed messages in component state. Later milestones will add conversation loading, render Markdown, and support streaming.

```text
index.html
  -> main.tsx
  -> app/App.tsx -> AuthProvider -> SessionGate
  -> app/router.tsx
      -> / -> AppLayout -> DashboardPage -> SystemHealth
          -> useSystemHealth -> services/api/health.ts
          -> GET /health + GET /health/database
          -> health state and status badges
      -> /chat -> AppLayout -> ChatPage
          -> access token from AuthContext
          -> services/api/chat.ts -> POST /ai/chat
          -> active conversation messages and replies
      -> /login -> LoginPage -> login(email, password)
          -> GET /users/me with Bearer token
          -> access token in AuthContext -> dashboard
          -> Sign Out revokes refresh session and clears token -> /login
      -> /register -> RegisterPage -> POST /auth/register
```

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
| `GET`  | `/health/database` | Opens a database session and runs the database health service |
| `POST` | `/auth/register`   | Creates a user account                                        |
| `POST` | `/auth/login`      | Authenticates credentials, returns an access token, and sets a refresh cookie |
| `POST` | `/auth/refresh`    | Rotates the refresh cookie and returns a new access token     |
| `POST` | `/auth/logout`     | Revokes the refresh-token family and clears the cookie       |
| `GET`  | `/users/me`        | Returns the authenticated user's profile                      |
| `POST` | `/ai/chat`         | Authenticated chat; creates or continues a conversation       |
| `GET`  | `/ai/conversations` | Lists conversations owned by the authenticated user           |
| `GET`  | `/ai/conversations/{conversation_id}/messages` | Lists messages if the user owns the conversation |

The basic health endpoint returns:

```json
{ "status": "healthy" }
```

The database endpoint depends on `SessionDep`, defined in `dependencies.py`. `SessionDep` resolves `get_session()` from `database.py` and provides the route with a SQLModel `Session`.

The route passes that session to `check_database_connection()` in `services/health_service.py`, which executes `SELECT 1`.

`database.py` creates the SQLAlchemy/SQLModel engine from the typed `DATABASE_URL` setting. `pool_pre_ping=True` verifies database connections before reuse.

Registration requests are validated by `schemas/auth.py`; passwords must be 12–128 characters. `auth_service.py` checks for an existing email through `user_repository.py`, hashes the password, and asks the repository to add and flush the user. The service owns the transaction: it commits on success and rolls back before re-raising a persistence error. The `users` table's unique email constraint remains the database-level guard against duplicates.

Login looks up the user through `user_repository.py` and verifies the submitted password against its stored hash. It returns a short-lived JWT with the user's ID as its subject and sets an HttpOnly refresh cookie. `refresh_token_service.py` stores only a SHA-256 hash of each opaque refresh token. Refresh rotates the token, rejects expired or replayed tokens, and revokes the token family on replay. Logout revokes the family. The cookie uses `SameSite=Lax`, path `/auth`, and `Secure` in production (or when `REFRESH_COOKIE_SECURE=true`); its lifetime is configured by `REFRESH_TOKEN_EXPIRE_DAYS`.

On application startup, the frontend exchanges the cookie at `/auth/refresh` before rendering routes. Refresh network failures show a retry state instead of silently treating the user as signed out. `get_current_user()` in `dependencies.py` reads the access-token Bearer header, validates it, and loads the active user. Missing, invalid, or inactive-user credentials receive `401 Unauthorized`.

`POST /ai/chat` requires `CurrentUser` and accepts a message plus an optional `conversation_id`. Without an ID, `chat_service.py` creates a conversation titled from the first message; with an ID, it verifies the conversation belongs to the caller. A mismatched or unknown ID returns `404`, and missing or invalid authentication returns `401`.

For each request, the chat service loads all stored messages for the conversation, appends the new user message, and sends that history to `llm_service.py`. User messages are stored before model generation and assistant replies are stored after success. The conversation list and message-history endpoints only return data belonging to the authenticated user. The frontend currently keeps the active conversation ID and displayed messages in component state; it does not yet load existing conversations.

`prompt_service.py` prepends a basic system prompt. `llm_service.py` calls Ollama's `POST /api/chat` API with the configured model and `stream: false`; model failures are returned to the caller as the controlled `502 Bad Gateway` response `AI generation failed`. The entire conversation history is currently sent without a token budget, so long conversations may exceed the model's context window.

```text
/auth/register -> auth_service.register_user
                -> user_repository.get_by_email
                -> hash password -> user_repository.create (add + flush)
                -> service commits, or rolls back and re-raises on error

/auth/login    -> auth_service.authenticate_user
                -> user_repository.get_by_email
                -> verify password -> create access token + refresh cookie/session

/auth/refresh  -> refresh_token_service.rotate_refresh_token
                -> revoke old token -> store replacement hash -> return new access token

/auth/logout   -> refresh_token_service.revoke_refresh_token -> clear refresh cookie
```

FastAPI documentation is available at `http://localhost:8000/docs`.

## Communication and startup

Docker Compose reads `.env` for database credentials and URLs.

1. PostgreSQL starts and runs its readiness health check.
2. The backend waits for PostgreSQL, applies `alembic upgrade head`, then starts Uvicorn on port `8000` after the backend startup tests described below.
3. The frontend installs its dependencies and starts Vite on port `5173`.
4. The browser loads the React application and router; the user can open the dashboard, chat, login, or registration route.
5. The dashboard's `useSystemHealth()` requests `/health` and `/health/database` in parallel through the API client.
6. `main.py` configures FastAPI and forwards requests to `routes.py`.
7. `/health/database` asks FastAPI's `SessionDep` dependency for a database session.
8. `dependencies.py` calls `get_session()` from `database.py`.
9. `health_service.py` executes `SELECT 1` through that session.
10. JSON status travels back through the API client and health hook to update the dashboard badges.
11. On `/login`, the frontend posts credentials to `/auth/login` with credentials enabled, requests `/users/me` with a Bearer access token, then keeps the token in `AuthContext` memory and redirects to the dashboard.
12. On startup, `App.tsx` posts to `/auth/refresh` with credentials enabled before rendering routes. The backend rotates the HttpOnly refresh cookie and returns a new access token.
13. Protected API calls retry once after a `401` by refreshing the access token. Sign out posts to `/auth/logout`, which revokes the refresh-token family and clears its cookie.
14. On `/register`, the frontend posts account details to `/auth/register`.
15. On `/chat`, `ChatPage` sends a message and the in-memory Bearer token to `/ai/chat`; the backend loads and persists conversation messages, prepends the system prompt, then sends the request to Ollama through `host.docker.internal:11434`.

Before Uvicorn starts, the backend entrypoint runs the test suite selected by `TEST_MODE`. When `RUN_COVERAGE=true`, it prints a coverage report. Failed tests prevent Uvicorn from starting.

```text
index.html
  -> main.tsx
  -> app/App.tsx -> app/router.tsx
  -> AppLayout -> DashboardPage -> SystemHealth
  -> useSystemHealth
  -> Promise.all([
       apiGet("/health"),
       apiGet("/health/database")
     ])
  -> main.py
  -> routes.py
  -> /health ----------------> JSON { status: "healthy" }
  -> /health/database
       -> dependencies.py (SessionDep)
       -> database.py (Session)
       -> services/health_service.py (SELECT 1)
       -> PostgreSQL
       -> JSON database status
  -> React state
  -> rendered UI

/login -> authService.login -> POST /auth/login -> access token
       -> authService.getCurrentUser -> GET /users/me (Bearer token) -> profile
       -> AuthContext in App memory -> dashboard
/startup -> POST /auth/refresh (HttpOnly cookie) -> rotate cookie -> access token
/protected request -> authenticatedFetch -> on 401 refresh once and retry once
/sign out -> POST /auth/logout -> revoke refresh-token family and clear cookie
/register -> authService.register -> POST /auth/register

/chat -> ChatPage -> POST /ai/chat (Bearer token, message, optional conversation_id)
      -> routes.py -> CurrentUser -> services/chat_service.py
      -> PostgreSQL conversation/message history
      -> services/prompt_service.py -> services/llm_service.py
      -> Ollama /api/chat -> JSON { conversation_id, response }

GET /ai/conversations -> current user's conversations
GET /ai/conversations/{id}/messages -> messages after ownership check
```

## Continuous integration

The `.github/workflows/ci.yml` workflow runs on pushes to `main` and pull requests targeting `main`.

- **Backend checks** use Python 3.15, install `backend/requirements.txt`, apply migrations to a temporary SQLite database and run `alembic check`, run `ruff check app tests` and `ruff format --check app tests`, then run `pytest`.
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
- `APP_VERSION`
- `ENVIRONMENT`
- `FRONTEND_URL`
- `JWT_SECRET_KEY`
- `JWT_ALGORITHM`
- `ACCESS_TOKEN_EXPIRE_MINUTES`
- `REFRESH_TOKEN_EXPIRE_DAYS` — refresh-cookie and refresh-session lifetime; defaults to `7`.
- `REFRESH_COOKIE_SECURE` — set to `true` to require HTTPS for the refresh cookie. Production environments always enable this.
- `TEST_MODE` — backend startup test selection: `all` (default), `unit`, `integration`, or `none`.
- `RUN_COVERAGE` — prints startup coverage when `true` (default); set to `false` to run tests without coverage.
- `OLLAMA_BASE_URL` — Ollama API base URL. The default is `http://host.docker.internal:11434`, which lets the Docker backend reach Ollama on the host.
- `OLLAMA_MODEL` — Ollama model name. The default is `llama3.2:1b`.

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

**Backend tests (local)**
git checkout -b test-branch-protection
git push -u origin test-branch-protection

git add .
git commit -m "refactor: establish structured backend architecture"
git push

```bash
cd backend
python -m pytest
```

The test setup supplies test-only settings and uses SQLite, so local test runs do not require your application's `DATABASE_URL`.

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

Use `alembic current` to check the revision applied to your database. The current chat schema migration adds the `conversations` and `messages` tables. Duplicate-email rejection and transaction rollback were also verified against PostgreSQL using temporary records, which were cleaned up. A dedicated PostgreSQL integration-test job is not yet part of CI.

**Migration safety:** Never edit a migration that has already been applied in production. Make a new revision for subsequent schema changes, and generate/review migrations against a development database before deploying them.

**Backend lint and formatting (local)**

Install the backend dependencies, then enable the repository's pre-commit hook once per clone. Before a commit, it runs Ruff formatting and safe lint auto-fixes, then verifies both checks. If Ruff changes files, the hook pauses the commit so you can review and stage those changes before retrying. Any remaining non-fixable issues must be corrected before the commit can proceed.

```bash
python -m pip install -r backend/requirements.txt
git config core.hooksPath .githooks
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

The backend container automatically applies pending Alembic migrations, runs tests with coverage, then starts Uvicorn. Configure these startup checks in `.env`:

```env
TEST_MODE=all
RUN_COVERAGE=true
```

Set `TEST_MODE` to `unit` or `integration` to run only that suite, or to `none` to skip tests. Set `RUN_COVERAGE=false` to run the selected tests without a coverage report. With `TEST_MODE=none`, coverage is skipped as well. These settings take effect when the backend container is recreated with `docker compose up --build -d backend`.

If a volume reset removed the database schema, recreate the backend with `docker compose up --build -d backend`; registered accounts must be created again after the reset.

Apply settings with `docker compose up -d backend`. The checks run whenever the backend container starts; if it’s already running, `docker compose up` won’t rerun them—use `docker compose restart backend` to trigger them again. If tests fail, the backend won’t start.

For `.env`-only changes, `docker compose up -d backend` recreates the backend with the updated values; use `--build` when the Dockerfile or startup script changes. A plain `docker compose up` does not rerun startup checks if the backend container is already running.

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
16. `backend/app/schemas/auth.py` and `backend/app/schemas/chat.py`
17. `backend/app/models/user.py`, `conversation.py`, and `message.py`
18. `backend/app/security/auth.py`
19. `backend/app/services/auth_service.py`
20. `backend/app/services/chat_service.py` and `prompt_service.py`
21. `backend/app/dependencies.py`
22. `backend/app/database.py`
23. `backend/migrations/versions/`
24. `backend/app/services/health_service.py` and `llm_service.py`
25. `backend/tests/integration/test_chat.py`
26. `frontend/src/features/chat/ChatPage.tsx` and `frontend/src/services/api/chat.ts`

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
