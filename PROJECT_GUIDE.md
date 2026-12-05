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
- `frontend/src/main.tsx` — starts React and mounts the application.
- `frontend/src/App.tsx` — main UI and frontend health request.
- `frontend/src/index.css` — global frontend styles.
- `frontend/package.json` — React/Vite dependencies and commands.
- `backend/` — Python FastAPI API.
- `backend/app/main.py` — creates the FastAPI app, enables CORS, and registers routes.
- `backend/app/routes.py` — HTTP endpoint definitions.
- `backend/app/database.py` — creates the database engine and session.
- `backend/app/config.py` — reserved for configuration; currently empty.
- `backend/requirements.txt` — FastAPI, Uvicorn, SQLModel, PostgreSQL, Alembic, and Pydantic dependencies.
- `docker-compose.yml` — starts the frontend, backend, and database.
- `.env.example` — environment/configuration template.
- `README.md` — setup summary and service URLs.

Generated dependencies such as `node_modules/`, `dist/`, virtual environments, and `.env` are excluded from Git.

## Frontend flow

1. `frontend/index.html` provides the `<div id="root">`.
2. `frontend/src/main.tsx` imports `App.tsx` and mounts it inside React's `StrictMode`.
3. `App.tsx` renders the page and performs an API request.
4. `frontend/src/index.css` supplies global styling.

Inside `App.tsx`, React starts with `health` set to `null`. The `useEffect` hook calls:

```text
VITE_API_BASE_URL + "/health"
```

The response updates React state. That state controls whether backend/database status or an error is displayed.

`package.json` provides:

- `npm run dev` — development server
- `npm run build` — TypeScript and production build
- `npm run lint` — lint frontend code

## Backend flow

`backend/app/main.py` creates the FastAPI application, allows requests from `http://localhost:5173`, permits `GET` methods, and registers the router.

`backend/app/routes.py` exposes:

| Method | Path      | Purpose                         |
| ------ | --------- | ------------------------------- |
| `GET`  | `/`       | Returns a welcome message       |
| `GET`  | `/health` | Checks that PostgreSQL responds |

The health endpoint opens a SQLModel session using `engine` from `database.py`, executes `SELECT 1`, and returns:

```json
{ "status": "healthy", "database": "connected" }
```

If database access fails, FastAPI returns HTTP `503` with `Database unavailable`.

`database.py` creates the SQLAlchemy/SQLModel engine from `DATABASE_URL`. `pool_pre_ping=True` verifies database connections before reuse.

FastAPI documentation is available at `http://localhost:8000/docs`.

## Communication and startup

Docker Compose reads `.env` for database credentials and URLs.

1. PostgreSQL starts and runs its readiness health check.
2. The backend waits for PostgreSQL, then starts Uvicorn on port `8000`.
3. The frontend starts Vite on port `5173`.
4. The browser loads `App.tsx`.
5. React sends `fetch("http://localhost:8000/health")`.
6. FastAPI receives the request through `main.py` and `routes.py`.
7. `routes.py` uses `database.py` and `DATABASE_URL` to connect to PostgreSQL.
8. JSON status travels back to React and updates the UI.

```text
index.html
  -> main.tsx
  -> App.tsx
  -> fetch(VITE_API_BASE_URL + "/health")
  -> main.py
  -> routes.py
  -> database.py
  -> PostgreSQL
  -> JSON response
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
5. `frontend/src/App.tsx`
6. `backend/app/main.py`
7. `backend/app/routes.py`
8. `backend/app/database.py`

## How to maintain this guide

Update this file in the same change that modifies project structure or behavior.

- Add every new file or module to the folder structure.
- Update request-flow diagrams for new UI, API, database, or external-service paths.
- Add every public endpoint to the endpoint table.
- Add environment variables to the configuration section.
- Add new Docker services to the services table.
- Remove outdated text instead of retaining temporary documentation.
- Update `README.md` only for setup or entry-point changes.

When detailed sections become difficult to scan, split them into files under `docs/` and keep this guide as the index.
