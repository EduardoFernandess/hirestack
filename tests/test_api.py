from datetime import datetime, timedelta, timezone
from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from hirestack.db import Base, get_db
from hirestack.main import create_app
from hirestack.workers import tasks as task_module


class FakeRedis:
    def __init__(self):
        self.data = {}

    def get(self, key):
        return self.data.get(key)

    def setex(self, key, _ttl, value):
        self.data[key] = value

    def delete(self, key):
        self.data.pop(key, None)


@pytest.fixture
def client(monkeypatch, tmp_path):
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)

    def override_db():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    def eager(app_id: str):
        db = Session()
        try:
            from hirestack.services import rank_application
            import uuid
            rank_application(db, uuid.UUID(app_id))
        finally:
            db.close()

    monkeypatch.setattr(task_module.rank_application_task, "delay", eager)
    monkeypatch.setenv("STORAGE_ROOT", str(tmp_path))
    from hirestack.config import get_settings
    get_settings.cache_clear()

    fake = FakeRedis()
    monkeypatch.setattr("hirestack.services.cache", lambda: fake)

    app = create_app()
    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as c:
        yield c
    get_settings.cache_clear()


def test_recruiting_flow(client):
    reg = client.post("/auth/register", json={"email": "recruiter@example.com", "password": "password123", "full_name": "Recruiter"})
    assert reg.status_code == 200
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    oauth = client.post(
        "/auth/oauth/google",
        json={
            "provider": "google",
            "subject": "google-sub-1",
            "email": "oauth@example.com",
            "full_name": "OAuth User",
            "client_id": "demo-google-client-id",
        },
    )
    assert oauth.status_code == 200

    job = client.post(
        "/jobs",
        headers=headers,
        json={"title": "Backend Engineer", "description": "Build APIs", "required_skills": "python,fastapi,postgres"},
    )
    assert job.status_code == 201
    job_id = job.json()["id"]

    resume = BytesIO(b"Experienced python and fastapi engineer with postgres knowledge.")
    applied = client.post(
        f"/jobs/{job_id}/applications",
        data={"email": "cand@example.com", "full_name": "Candidate"},
        files={"resume": ("resume.txt", resume, "text/plain")},
    )
    assert applied.status_code == 202
    assert applied.json()["status"] == "ranked"
    assert applied.json()["rank_score"] == 1.0

    apps = client.get(f"/jobs/{job_id}/applications", headers=headers)
    assert apps.status_code == 200
    app_id = apps.json()[0]["id"]

    when = (datetime.now(timezone.utc) + timedelta(days=3)).isoformat()
    interview = client.post(f"/applications/{app_id}/interviews", headers=headers, json={"scheduled_for": when})
    assert interview.status_code == 201

    analytics = client.get(f"/jobs/{job_id}/analytics", headers=headers)
    assert analytics.status_code == 200
    stages = analytics.json()["stages"]
    assert stages["application_received"] >= 1
    assert stages["application_ranked"] >= 1
    assert stages["interview_scheduled"] >= 1
