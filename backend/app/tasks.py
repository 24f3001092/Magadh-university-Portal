"""Background task stubs. Wire real providers (SMTP, SMS gateway, PDF engine)
here; the portal calls them with .delay() and never blocks a web request."""
import logging

from app.celery_app import celery

logger = logging.getLogger(__name__)


@celery.task(name="tasks.send_email")
def send_email(to: str, subject: str, body: str):
    # Replace with SMTP/SendGrid/etc. Never log full personal data in production.
    logger.info("email queued to=%s subject=%s", to, subject)
    return True


@celery.task(name="tasks.send_sms")
def send_sms(to: str, message: str):
    logger.info("sms queued to=%s", to)
    return True


@celery.task(name="tasks.notify_application_state")
def notify_application_state(application_id: int, to: str, state: str):
    send_email.delay(to, f"Application {application_id} update", f"Status: {state}")
    return True


@celery.task(name="tasks.generate_certificate_pdf")
def generate_certificate_pdf(application_id: int):
    # Replace with the official certificate template engine (e.g. WeasyPrint).
    logger.info("pdf generation requested for application %s", application_id)
    return True
