from celery import Celery
from hirestack.config import get_settings
s = get_settings()
celery_app = Celery("hirestack", broker=s.celery_broker_url, backend=s.celery_result_backend, include=["hirestack.workers.tasks"])
celery_app.conf.update(task_serializer="json", accept_content=["json"], result_serializer="json", task_acks_late=True)
