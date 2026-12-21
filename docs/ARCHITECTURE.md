# Architecture

This project is still incomplete. The notes below reflect what is implemented right now.

## Backend structure

The FastAPI backend follows a repository -> service -> endpoint layout:

- `app/api/v1/endpoints/`: HTTP and WebSocket route handlers.
- `app/api/deps.py`: FastAPI dependency wiring (DB session, repositories, services, current user).
- `app/services/`: business logic, orchestration, LLM providers, memory, tools, realtime manager, analytics.
- `app/repositories/`: SQLAlchemy query layer.
- `app/models/`: ORM models (`User`, `Mission`, `Department`, `Agent`, `Task`, `MemoryEntry`, `Artifact`).
- `app/schemas/`: Pydantic request and response schemas.
- `app/core/`: settings (`pydantic-settings`), JWT/password helpers, `structlog` setup.

## Key design choices

- **UUID primary keys** across models using SQLAlchemy's dialect-agnostic `Uuid` type so tests can run on SQLite while Docker/production runs Postgres.
- **JWT auth** with short-lived access tokens (carrying the user role) and refresh tokens scoped strictly to `/api/v1/auth/refresh` via a `type` claim.
- **Pluggable LLM providers** (`app/services/llm/`): Gemini, Anthropic, and a deterministic `SimulatedProvider` fallback when no API key is configured.
- **Background mission pipeline** (`app/services/orchestration_service.py`): runs board review, org planning, task execution with optional tool calls (`create_artifact`, `web_fetch`), department review, and reflection. Reflection writes lessons into `memory_entries` for retrieval during future missions.
- **Memory embeddings and vector search** (`app/services/memory/`): defaults to zero-dependency hash embeddings and an in-process numpy store; `fastembed` and `QDRANT_URL` are opt-in.
- **Realtime updates** (`app/services/realtime.py`): in-process WebSocket `ConnectionManager` broadcasting mission and task state changes to `/api/v1/ws/missions/{id}`.

## Current limitations

- Orchestration uses FastAPI `BackgroundTasks` instead of a separate worker queue (Redis is provisioned in `docker-compose.yml` but not yet used by Celery/ARQ).
- WebSocket broadcasting is single-process only.
- In-process vector memory does not persist across restarts unless `QDRANT_URL` is configured.
- Agents are ephemeral per mission.
- Tooling is limited to `create_artifact` and read-only `web_fetch`.

## Frontend structure

The frontend is a Next.js App Router app (`frontend/src/`):

- `app/`: routes for landing, login, dashboard, missions (`new`, `[id]`), memory, analytics, plus partial/wip pages for agents and organization.
- `components/`: shared UI primitives, layout shell, and org chart view.
- `lib/api.ts`: typed fetch wrapper that attaches the bearer token and retries once after refreshing on 401.
- `lib/auth.ts`: client-side token storage in `localStorage`.
