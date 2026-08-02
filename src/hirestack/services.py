from __future__ import annotations
from datetime import datetime
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from hirestack.auth import hash_password
from hirestack.integrations.llm import rank_resume
from hirestack.integrations.storage import ObjectStorage
from hirestack.models import Application, Candidate, FunnelEvent, Interview, Job, User
import redis

_redis = None

def cache() -> redis.Redis:
    global _redis
    if _redis is None:
        from hirestack.config import get_settings
        _redis = redis.Redis.from_url(get_settings().redis_url, decode_responses=True)
    return _redis

class DomainError(Exception):
    def __init__(self, code: str, message: str):
        self.code, self.message = code, message
        super().__init__(message)

def register_user(db: Session, *, email: str, password: str, full_name: str) -> User:
    if db.scalar(select(User).where(User.email == email.lower())):
        raise DomainError("email_taken", "Email already registered")
    user = User(email=email.lower(), full_name=full_name, hashed_password=hash_password(password))
    db.add(user); db.commit(); db.refresh(user)
    return user

def oauth_login(db: Session, *, provider: str, subject: str, email: str, full_name: str) -> User:
    user = db.scalar(select(User).where(User.oauth_provider == provider, User.oauth_subject == subject))
    if user is None:
        user = db.scalar(select(User).where(User.email == email.lower()))
        if user is None:
            user = User(email=email.lower(), full_name=full_name, oauth_provider=provider, oauth_subject=subject)
            db.add(user)
        else:
            user.oauth_provider, user.oauth_subject = provider, subject
        db.commit(); db.refresh(user)
    return user

def create_job(db: Session, *, owner: User, title: str, description: str, required_skills: str) -> Job:
    job = Job(owner_id=owner.id, title=title, description=description, required_skills=required_skills)
    db.add(job); db.commit(); db.refresh(job)
    _funnel(db, job.id, "job_created")
    return job

def apply_to_job(db: Session, *, job_id, email: str, full_name: str, resume_bytes: bytes, filename: str) -> Application:
    job = db.get(Job, job_id)
    if job is None or job.status != "open":
        raise DomainError("job_closed", "Job not open")
    storage = ObjectStorage()
    key = storage.put_bytes(resume_bytes, suffix="." + filename.rsplit(".", 1)[-1] if "." in filename else ".txt")
    text = resume_bytes.decode("utf-8", errors="ignore")
    candidate = Candidate(email=email.lower(), full_name=full_name, resume_key=key, resume_text=text)
    db.add(candidate); db.flush()
    app = Application(job_id=job.id, candidate_id=candidate.id, status="received")
    db.add(app); db.commit(); db.refresh(app)
    _funnel(db, job.id, "application_received")
    return app

def rank_application(db: Session, application_id) -> Application:
    app = db.get(Application, application_id)
    if app is None:
        raise DomainError("not_found", "Application not found")
    if app.status in {"ranked", "interview_scheduled", "rejected", "hired"}:
        return app
    score, rationale = rank_resume(resume_text=app.candidate.resume_text, required_skills=app.job.required_skills)
    app.rank_score = score
    app.rank_rationale = rationale
    app.status = "ranked"
    db.commit(); db.refresh(app)
    _funnel(db, app.job_id, "application_ranked")
    try:
        cache().delete(f"analytics:{app.job_id}")
    except Exception:
        pass
    return app

def schedule_interview(db: Session, *, application_id, when: datetime) -> Interview:
    app = db.get(Application, application_id)
    if app is None:
        raise DomainError("not_found", "Application not found")
    interview = Interview(application_id=app.id, scheduled_for=when)
    app.status = "interview_scheduled"
    db.add(interview); db.commit(); db.refresh(interview)
    _funnel(db, app.job_id, "interview_scheduled")
    return interview

def _funnel(db: Session, job_id, stage: str) -> None:
    db.add(FunnelEvent(job_id=job_id, stage=stage, count=1))
    db.commit()

def analytics_for_job(db: Session, job_id) -> dict:
    key = f"analytics:{job_id}"
    try:
        cached = cache().get(key)
        if cached:
            import json
            return json.loads(cached)
    except Exception:
        pass
    rows = db.execute(
        select(FunnelEvent.stage, func.sum(FunnelEvent.count)).where(FunnelEvent.job_id == job_id).group_by(FunnelEvent.stage)
    ).all()
    payload = {"job_id": str(job_id), "stages": {stage: int(total) for stage, total in rows}}
    try:
        import json
        cache().setex(key, 60, json.dumps(payload))
    except Exception:
        pass
    return payload
