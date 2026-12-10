"""Celery application for background jobs (emails, SMS stubs, PDF generation).

Run a worker with:
    cd backend && celery -A app.celery_app:celery worker --loglevel=info
"""
import os

from celery import Celery

from app.config import config_from_env

_config = config_from_env()

celery = Celery(
    "magadh_portal",
    broker=_config.CELERY_BROKER_URL,
    backend=_config.CELERY_BROKER_URL,
)

celery.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="Asia/Kolkata",
    enable_utc=True,
)
