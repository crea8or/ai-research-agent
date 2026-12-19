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
4. Enable the repository Git hooks (requires Python; install `backend/requirements.txt` locally so pre-commit can run Ruff):

   python scripts/install_hooks.py

   Pre-commit verifies Ruff formatting/lint and documentation freshness (`scripts/check_docs.py`) before each commit.
5. Install and start Ollama, then pull the configured models:

   ollama pull llama3.2:1b
   ollama pull nomic-embed-text

6. Run:

   docker compose up --build

## Services

- Frontend: http://localhost:5173
- Backend: http://localhost:8000
- API Documentation: http://localhost:8000/docs
- Database: localhost:5432

## Tests and evaluation

Backend tests use SQLite and do not require PostgreSQL or Ollama for the default suite; PostgreSQL/pgvector integration tests run when `TEST_DATABASE_URL` points at a dedicated `_test` database (as in CI) and are skipped otherwise. Tests run in CI or on demand, and `TEST_MODE` can make them a startup gate. The evaluation harness uses live Ollama, scores the dataset, and writes `backend/evaluation-report.json`. Commands and details for both are in [PROJECT_GUIDE.md](PROJECT_GUIDE.md).

## Project Status

- Application foundation, health checks, and JWT authentication.
- Persistent AI chat backed by local Ollama, with token-budgeted context and token usage tracking.
- Per-user long-term memories injected into chat prompts.
- Automatic conversation summarization that preserves earlier facts.
- Streaming AI chat responses via Server-Sent Events, with a Stop button in the UI.
- Local text embeddings via Ollama `nomic-embed-text` used by document ingestion (not yet used for chat/memory retrieval).
- PDF/TXT document upload with text extraction, chunking, embedding generation, and pgvector storage, plus per-user document listing.
- Lightweight evaluation harness combining expected-fact coverage with an LLM-as-judge rubric.
