from __future__ import annotations
from datetime import datetime
from uuid import UUID
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from hirestack.auth import create_token, get_current_user, verify_password
from hirestack.config import get_settings
from hirestack.db import get_db
from hirestack.models import Application, Job, User
from hirestack.services import DomainError, analytics_for_job, apply_to_job, create_job, oauth_login, register_user, schedule_interview
from hirestack.workers.tasks import rank_application_task

router = APIRouter()

class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: str

class LoginIn(BaseModel):
    email: EmailStr
    password: str

class OAuthIn(BaseModel):
    provider: str = "google"
    subject: str
    email: EmailStr
    full_name: str
    client_id: str

class JobIn(BaseModel):
    title: str
    description: str
    required_skills: str = ""

class InterviewIn(BaseModel):
    scheduled_for: datetime

@router.get("/health")
def health():
    return {"status": "ok"}

@router.post("/auth/register")
def register(payload: RegisterIn, db: Session = Depends(get_db)):
    try:
        user = register_user(db, email=payload.email, password=payload.password, full_name=payload.full_name)
    except DomainError as exc:
        raise HTTPException(400, detail={"code": exc.code, "message": exc.message}) from exc
    return {"user_id": str(user.id), "access_token": create_token(str(user.id))}

@router.post("/auth/token")
def login(payload: LoginIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if user is None or not user.hashed_password or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(401, "Invalid credentials")
    return {"access_token": create_token(str(user.id)), "token_type": "bearer"}

@router.post("/auth/oauth/google")
def google_oauth(payload: OAuthIn, db: Session = Depends(get_db)):
    if payload.client_id != get_settings().oauth_google_client_id:
        raise HTTPException(400, "Invalid OAuth client")
    user = oauth_login(db, provider=payload.provider, subject=payload.subject, email=payload.email, full_name=payload.full_name)
    return {"access_token": create_token(str(user.id)), "token_type": "bearer"}

@router.post("/jobs", status_code=201)
def post_job(payload: JobIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    job = create_job(db, owner=user, title=payload.title, description=payload.description, required_skills=payload.required_skills)
    return {"id": str(job.id), "title": job.title, "status": job.status}

@router.get("/jobs")
def list_jobs(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    jobs = db.scalars(select(Job).where(Job.owner_id == user.id)).all()
    return [{"id": str(j.id), "title": j.title, "status": j.status, "required_skills": j.required_skills} for j in jobs]

@router.post("/jobs/{job_id}/applications", status_code=202)
async def apply(job_id: UUID, email: EmailStr = Form(...), full_name: str = Form(...), resume: UploadFile = File(...), db: Session = Depends(get_db)):
    content = await resume.read()
    try:
        app = apply_to_job(db, job_id=job_id, email=email, full_name=full_name, resume_bytes=content, filename=resume.filename or "resume.txt")
    except DomainError as exc:
        raise HTTPException(400, detail={"code": exc.code, "message": exc.message}) from exc
    rank_application_task.delay(str(app.id))
    db.expire_all()
    app = db.get(Application, app.id)
    return {"id": str(app.id), "status": app.status, "rank_score": app.rank_score}

@router.get("/jobs/{job_id}/applications")
def list_apps(job_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if job is None or job.owner_id != user.id:
        raise HTTPException(404, "Job not found")
    apps = db.scalars(select(Application).where(Application.job_id == job_id)).all()
    return [{"id": str(a.id), "status": a.status, "rank_score": a.rank_score, "rationale": a.rank_rationale} for a in apps]

@router.post("/applications/{application_id}/interviews", status_code=201)
def book_interview(application_id: UUID, payload: InterviewIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    app = db.get(Application, application_id)
    if app is None or app.job.owner_id != user.id:
        raise HTTPException(404, "Application not found")
    interview = schedule_interview(db, application_id=application_id, when=payload.scheduled_for)
    return {"id": str(interview.id), "status": interview.status, "scheduled_for": interview.scheduled_for.isoformat()}

@router.get("/jobs/{job_id}/analytics")
def job_analytics(job_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if job is None or job.owner_id != user.id:
        raise HTTPException(404, "Job not found")
    return analytics_for_job(db, job_id)
