# HireStack

HireStack is an AI-assisted recruiting platform shaped like an early-stage startup backend. Recruiters authenticate with JWT or a Google OAuth demo endpoint, publish jobs, accept resume uploads into object storage, rank candidates through a pluggable LLM worker, schedule interviews, and inspect funnel analytics with Redis caching.

## What was built

- JWT auth plus Google OAuth-compatible demo login
- Job posting and application intake with resume storage
- Celery ranking worker using a mock LLM skill-overlap scorer
- Interview scheduling
- Funnel analytics with short-TTL Redis cache
- Docker Compose multi-process topology (API + worker + Postgres + Redis)
- Pytest coverage of the core recruiting flow

## Technologies and why they were chosen

| Technology | Role | Why |
|---|---|---|
| FastAPI | API gateway | Async-friendly HTTP/OpenAPI surface |
| SQLAlchemy + Alembic | Data layer | Clear domain modeling and migrations |
| PostgreSQL | System of record | Relational integrity for hiring workflows |
| Celery + Redis | Ranking worker/broker | Separates slow AI work from request latency |
| Local object storage (S3-shaped) | Resume files | Demonstrates storage keys without cloud lock-in |
| Mock LLM provider | Ranking | Testable AI boundary with real plugin point |
| Redis cache | Analytics | Shows cache-aside for dashboard reads |
| Docker Compose | Runtime | Multi-service local realism |
| Pytest | Quality gate | End-to-end recruiting path verification |

## What this project demonstrates

- Multi-service startup architecture on one Compose network
- Human auth (JWT/OAuth) vs background AI processing
- Storage abstraction ready for S3
- Cache invalidation when rankings change
- Product funnel metrics for hiring stages

## Requirements

- Python 3.12+
- uv
- Docker / Docker Compose

## Quick start (Docker Compose)

```bash
git clone https://github.com/EduardoFernandess/hirestack.git
cd hirestack
cp .env.example .env
docker compose up --build
```

- API: http://localhost:8003/health
- Docs: http://localhost:8003/docs
- Postgres host port: `5435`
- Redis host port: `6382`

## Local run (API on the host)

```bash
git clone https://github.com/EduardoFernandess/hirestack.git
cd hirestack
cp .env.example .env
uv sync --group dev
docker compose up -d db redis
```

Host `.env`:

```env
DATABASE_URL=postgresql+psycopg://hirestack:hirestack@127.0.0.1:5435/hirestack
REDIS_URL=redis://127.0.0.1:6382/0
CELERY_BROKER_URL=redis://127.0.0.1:6382/1
CELERY_RESULT_BACKEND=redis://127.0.0.1:6382/2
STORAGE_ROOT=./media
SECRET_KEY=dev-only-change-me-in-production-32chars
OAUTH_GOOGLE_CLIENT_ID=demo-google-client-id
LLM_PROVIDER=mock
```

```bash
PYTHONPATH=src uv run alembic upgrade head
PYTHONPATH=src uv run uvicorn hirestack.main:app --reload --port 8003
```

Worker:

```bash
PYTHONPATH=src uv run celery -A hirestack.workers.celery_app.celery_app worker --loglevel=INFO
```

## Demo flow

1. `POST /auth/register`
2. `POST /jobs` with Bearer token and `required_skills` like `python,fastapi`
3. `POST /jobs/{id}/applications` multipart form with resume file
4. `GET /jobs/{id}/applications` to see rank score
5. `POST /applications/{id}/interviews`
6. `GET /jobs/{id}/analytics`

## Tests

```bash
uv sync --group dev
uv run pytest
```

## Known limitations

- LLM provider is mock-only by default
- Object storage is local filesystem with S3-like keys
- OAuth endpoint is a demo contract (no live Google token exchange)

## License

MIT
