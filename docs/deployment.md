# Deployment

Services: API, Celery worker, Postgres, Redis. Optional S3 later by swapping `ObjectStorage`.

Env: `DATABASE_URL`, `REDIS_URL`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`, `SECRET_KEY`, `STORAGE_ROOT`, `OAUTH_GOOGLE_CLIENT_ID`, `LLM_PROVIDER`.

Deployable on Docker VPS, Railway/Render, or AWS ECS + RDS + ElastiCache + S3.
