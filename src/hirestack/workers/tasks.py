from hirestack.db import SessionLocal
from hirestack.services import rank_application
from hirestack.workers.celery_app import celery_app

@celery_app.task(name="hirestack.rank_application")
def rank_application_task(application_id: str) -> dict:
    db = SessionLocal()
    try:
        app = rank_application(db, application_id)
        return {"id": str(app.id), "status": app.status, "score": app.rank_score}
    finally:
        db.close()
