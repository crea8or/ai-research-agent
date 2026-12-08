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

## Project Status

Day 1: Application foundation and authentication.
Local Ollama text generation endpoint and Docker host integration.
