# AI Research & Execution Agent

For the maintained project structure, file relationships, runtime flow, and extension notes, see [PROJECT_GUIDE.md](PROJECT_GUIDE.md).

A production-minded AI application built incrementally
using open-source technologies.

## Tech Stack

- React + TypeScript + Vite
- Python + FastAPI
- PostgreSQL
- SQLAlchemy
- Docker Compose
- Ollama

## Prerequisites

- Python 3.15+
- Node.js 26+
- Docker Desktop
- Ollama
- Git

## Setup

1. Clone the repository.
2. Copy `.env.example` to `.env`.
3. Configure local environment variables.
4. Install and start Ollama, then pull the configured model:

   ollama pull llama3.2:1b

5. Run:

   docker compose up --build

## Services

- Frontend: http://localhost:5173
- Backend: http://localhost:8000
- API Documentation: http://localhost:8000/docs
- Database: localhost:5432

## Tests

Backend tests do not run during container startup by default. Run them in CI or on demand:

```bash
docker compose exec backend python -m pytest
```

To make startup tests a hard gate instead, set `TEST_MODE=all` (or `unit`/`integration`) in `.env`; a failing test then prevents the backend from starting. Local runs use SQLite and do not need PostgreSQL or Ollama:

```bash
cd backend
python -m pytest
```

## Evaluation

The backend includes a lightweight evaluation harness that requires Ollama but no database or authentication. Run it inside the backend container:

```bash
docker compose exec backend python -m app.evaluation.runner
```

It generates answers for `backend/evaluations/datasets/general_qa.json`, scores expected-fact coverage and LLM-judge correctness/relevance/completeness, prints aggregate metrics, and writes `backend/evaluation-report.json`. See `PROJECT_GUIDE.md` for the flow and the rationale for implementing the fundamentals before adopting frameworks such as DeepEval, Ragas, LangSmith, MLflow, or Promptfoo.

## Project Status

- Application foundation, health checks, and JWT authentication.
- Persistent AI chat backed by local Ollama, with token-budgeted context and token usage tracking.
- Per-user long-term memories injected into chat prompts.
- Automatic conversation summarization that preserves earlier facts.
- Streaming AI chat responses via Server-Sent Events, with a Stop button in the UI.
- Lightweight evaluation harness combining expected-fact coverage with an LLM-as-judge rubric.
