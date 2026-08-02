# HireStack Architecture

```text
Recruiter / Candidate
        │
     FastAPI API
        │
   ┌────┴────┐
Postgres   Redis ← Celery ranking worker
        │
   Object storage (resumes)
```

Boot: settings → FastAPI routes → SQLAlchemy sessions; worker process consumes ranking tasks; analytics reads funnel events with cache-aside.
