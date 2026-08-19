"""Celery application factory."""
from __future__ import annotations

from celery import Celery
from app.core.config import settings


def create_celery_app() -> Celery:
    celery = Celery(
        "aqi_worker",
        broker=settings.CELERY_BROKER_URL,
        backend=settings.CELERY_RESULT_BACKEND,
        include=[
            "app.data.tasks",
            "app.ml.tasks",
            "app.hcho.tasks",
        ],
    )

    celery.conf.update(
        task_serializer="json",
        result_serializer="json",
        accept_content=["json"],
        timezone="Asia/Kolkata",
        enable_utc=True,
        task_track_started=True,
        task_acks_late=True,
        worker_prefetch_multiplier=1,
        task_routes={
            "app.data.tasks.*": {"queue": "ingestion"},
            "app.ml.tasks.*": {"queue": "ml"},
            "app.hcho.tasks.*": {"queue": "processing"},
        },
        beat_schedule={
            "ingest-firms-daily": {
                "task": "app.data.tasks.ingest_firms_data",
                "schedule": 86400.0,  # daily
            },
            "run-hotspot-detection-daily": {
                "task": "app.hcho.tasks.run_hotspot_detection",
                "schedule": 86400.0,
            },
        },
    )

    return celery


celery_app = create_celery_app()
