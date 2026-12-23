# Prometheus

> **Status: Incomplete / Work in Progress**
>
> Prometheus is under active development and is not production-ready. Core mission orchestration, auth, memory, basic tools, WebSocket updates, and analytics work locally, but distributed workers, persistent vector storage, sandboxed execution, CI/CD, and stricter security controls are not built yet.

Prometheus is a FastAPI + Next.js platform where you submit a mission and a hierarchy of LLM agents (board, departments, workers, reviewers) plans and runs tasks to produce deliverables.

## What is currently built

- **Backend (`backend/`)**: FastAPI with SQLAlchemy + Alembic migrations, PostgreSQL (or SQLite for local dev/tests), JWT access and refresh auth, structured logging via `structlog`, and a pytest suite.
- **Mission pipeline**: `POST /api/v1/missions` kicks off a background pipeline (board approval -> org planning -> task execution -> department review -> reflection) using Gemini, Anthropic, or a deterministic simulated provider when no API key is configured.
- **Memory**: Reflection notes are saved to `memory_entries` and queried before planning later missions. Uses local hash embeddings and an in-process numpy vector store by default, with optional `fastembed` and Qdrant support via env vars.
- **Tools & artifacts**: Workers can call `create_artifact` (stores downloadable deliverables in the DB) and `web_fetch` (read-only URL fetch with basic SSRF checks). No shell/code execution or external write integrations exist yet.
- **Realtime & analytics**: In-process WebSocket updates at `/api/v1/ws/missions/{id}` (token passed as a query param), plus `GET /api/v1/analytics/overview` aggregating task completion/failure counts by role across a user's missions.
- **Frontend (`frontend/`)**: Next.js (App Router), TypeScript, Tailwind CSS. Includes login/register, dashboard, missions list/create/detail with live updates and artifact downloads, memory search, and analytics views.

## What is still missing / incomplete

- Background jobs run in FastAPI `BackgroundTasks` (single process, lost on restart) instead of a durable worker queue (Celery/ARQ).
- WebSocket pub/sub is in-memory only and does not scale across multiple backend instances (Redis is in `docker-compose.yml` but not wired up for pub/sub yet).
- Default vector search is ephemeral and resets on restart; Qdrant is not included in `docker-compose.yml`.
- Agents are created fresh per mission, so there is no persistent per-agent history.
- No sandboxed code execution, write integrations, or human-in-the-loop approval gates.
- No rate limiting, token/cost caps, production RBAC hardening, observability (`/metrics` / tracing), or CI/CD pipeline.

## Quick start

### Docker Compose

```bash
./scripts/init.sh
docker compose up --build
```

- Frontend: `http://localhost:3000`
- Backend API docs: `http://localhost:8000/api/docs`

### Manual local dev

Backend:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -r requirements-dev.txt
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

Frontend:

```bash
cd frontend
cp .env.local.example .env.local
npm install
npm run dev
```

## Configuration

Key settings in `backend/.env`:

```bash
LLM_PROVIDER=auto            # auto | gemini | anthropic | simulated
GEMINI_API_KEY=
ANTHROPIC_API_KEY=
EMBEDDING_PROVIDER=hashing   # hashing | fastembed
QDRANT_URL=                  # optional; uses in-process store when unset
```

Without any API keys, `LLM_PROVIDER=auto` falls back to the simulated provider so you can run the full flow locally.

## Tests

```bash
cd backend
pytest
```

Tests run against an in-memory SQLite database with no external services required.

## Layout

```text
.
├── backend/       FastAPI service, Alembic migrations, pytest suite
├── frontend/      Next.js App Router app
├── docs/          ARCHITECTURE.md, SETUP.md
├── scripts/       init.sh
├── docker-compose.yml
└── LICENSE
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/SETUP.md](docs/SETUP.md) for more detail.

## License

[MIT](LICENSE)
