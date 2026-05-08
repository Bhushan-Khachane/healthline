from celery import Celery

from app.config import settings

celery_app = Celery(
    "healthline",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=[
        "app.tasks.reminder_tasks",
        "app.tasks.report_tasks",
        "app.tasks.tracking_tasks",
        "app.tasks.sync_tasks",
        "app.tasks.call_tasks",
        "app.tasks.campaign_tasks",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Kolkata",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=600,
    worker_prefetch_multiplier=1,
    broker_connection_retry_on_startup=True,
)
