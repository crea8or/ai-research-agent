# Project Guide

This is the single maintained reference for understanding and extending the AI Research & Execution Agent.

Keep this file updated whenever a folder, service, endpoint, data model, external integration, or important code flow changes.

## What this project is

A small full-stack **AI Research & Execution Agent** currently providing only its application foundation.

```text
Browser
  ↓ HTTP
React frontend
  ↓ REST API
FastAPI backend
  ↓ SQL
PostgreSQL
```

The project is at **Day 1/application foundation** stage. The AI agent and research/execution features are not implemented yet.

## Folder structure

- `frontend/` — React + TypeScript user interface.
- `frontend/src/main.tsx` — imports global styles and mounts the React application in `StrictMode`.
- `frontend/src/app/App.tsx` — provides the React Router configuration to the application.
- `frontend/src/app/router.tsx` — maps the root route to the application layout and dashboard.
- `frontend/src/components/layout/` — shared application shell: header, sidebar, and nested route outlet.
- `frontend/src/components/ui/` — reusable UI primitives such as cards and status badges.
- `frontend/src/features/dashboard/` — dashboard page and system-health presentation.
- `frontend/src/hooks/useSystemHealth.ts` — loads and tracks backend and database health state.
- `frontend/src/services/api/` — shared API client and health endpoint functions.
- `frontend/src/types/api.ts` — TypeScript response types for health endpoints.
- `frontend/src/index.css` — global styles and Tailwind CSS entry point.
- `frontend/package.json` — React, React Router, Vite, Tailwind CSS dependencies, and commands.
- `backend/` — Python FastAPI API.
- `backend/app/main.py` — application entrypoint; loads settings, logging, CORS, exception handling, and routes.
- `backend/app/config.py` — typed application settings loaded from `.env` using Pydantic.
- `backend/app/database.py` — creates the SQLModel engine and database session generator.
- `backend/app/dependencies.py` — defines the reusable FastAPI `SessionDep` database dependency.
- `backend/app/routes.py` — HTTP endpoint definitions.
- `backend/app/services/health_service.py` — database health-check business logic.
- `backend/app/exceptions/handlers.py` — global unexpected-exception response handler.
- `backend/app/logging_config.py` — application logging configuration.
- `backend/app/services/` — service-layer code shared with or reused by routes.
- `backend/requirements.txt` — FastAPI, Uvicorn, SQLModel, PostgreSQL, Alembic, Pydantic Settings, and dotenv dependencies.
- `docker-compose.yml` — starts the frontend, backend, and database.
- `.env.example` — environment/configuration template.
- `README.md` — setup summary and service URLs.

Generated dependencies such as `node_modules/`, `dist/`, virtual environments, and `.env` are excluded from Git.

## Frontend flow

1. `frontend/index.html` provides the `<div id="root">`.
2. `frontend/src/main.tsx` imports global styles and mounts `app/App.tsx` inside React's `StrictMode`.
3. `app/App.tsx` renders the router from `app/router.tsx`.
4. The `/` route renders `AppLayout`, which provides the shared sidebar and header around its nested route.
5. The index route renders `DashboardPage`, which includes the `SystemHealth` feature component.
6. `SystemHealth` uses `useSystemHealth()` to load application and database status in parallel.
7. `services/api/health.ts` calls `apiGet()` from the shared API client for `/health` and `/health/database`.
8. The API client uses `VITE_API_BASE_URL`, falling back to `http://localhost:8000`, and rejects non-success HTTP responses.
9. The health hook tracks loading, results, and errors; a failure of either request displays an error. Successful results are rendered as status badges.

```text
index.html
  -> main.tsx
  -> app/App.tsx
  -> app/router.tsx
  -> AppLayout (Sidebar + Header + Outlet)
  -> DashboardPage
  -> SystemHealth
  -> useSystemHealth
  -> services/api/health.ts
  -> services/api/client.ts
  -> GET /health + GET /health/database
  -> health state and status badges
```

`package.json` provides:

- `npm run dev` — development server
- `npm run build` — TypeScript and production build
- `npm run lint` — lint frontend code

The frontend uses React Router for page routing and Tailwind CSS 4 through the Vite plugin. In Docker Compose, the frontend runs `npm install --include=dev` at startup so the persistent `/app/node_modules` volume stays synchronized with the mounted package files.

## Backend flow

`backend/app/main.py` loads typed settings through `get_settings()` and creates the FastAPI application.

- Application name, description, and version come from `config.py`.
- CORS is restricted using `FRONTEND_URL`.
- Logging is configured before routes run.
- Unhandled exceptions use `handle_unexpected_exception`.
- `routes.py` is registered as the application router.

`backend/app/routes.py` exposes:

| Method | Path      | Purpose                         |
| ------ | --------- | ------------------------------- |
| `GET` | `/` | Returns a welcome message and running status |
| `GET` | `/health` | Returns basic backend health |
| `GET` | `/health/database` | Opens a database session and runs the database health service |

The basic health endpoint returns:

```json
{ "status": "healthy" }
```

The database endpoint depends on `SessionDep`, defined in `dependencies.py`. `SessionDep` resolves `get_session()` from `database.py` and provides the route with a SQLModel `Session`.

The route passes that session to `check_database_connection()` in `services/health_service.py`, which executes `SELECT 1`.

`database.py` creates the SQLAlchemy/SQLModel engine from the typed `DATABASE_URL` setting. `pool_pre_ping=True` verifies database connections before reuse.

FastAPI documentation is available at `http://localhost:8000/docs`.

## Communication and startup

Docker Compose reads `.env` for database credentials and URLs.

1. PostgreSQL starts and runs its readiness health check.
2. The backend waits for PostgreSQL, then starts Uvicorn on port `8000`.
3. The frontend installs its dependencies and starts Vite on port `5173`.
4. The browser loads the React application, router, shared layout, and dashboard.
5. `useSystemHealth()` requests `/health` and `/health/database` in parallel through the API client.
6. `main.py` configures FastAPI and forwards requests to `routes.py`.
7. `/health/database` asks FastAPI's `SessionDep` dependency for a database session.
8. `dependencies.py` calls `get_session()` from `database.py`.
9. `health_service.py` executes `SELECT 1` through that session.
10. JSON status travels back through the API client and health hook to update the dashboard badges.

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
```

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

Inside Docker, the backend uses host `db`. In the browser, the frontend uses `localhost:8000`.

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
```

Useful Commands:

```bash
docker compose logs -f backend

git add .
git commit -m "refactor: establish structured backend architecture"
git push
```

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
10. `frontend/src/services/api/client.ts` and `health.ts`
11. `backend/app/main.py`
12. `backend/app/config.py`
13. `backend/app/routes.py`
14. `backend/app/dependencies.py`
15. `backend/app/database.py`
16. `backend/app/services/health_service.py`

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
