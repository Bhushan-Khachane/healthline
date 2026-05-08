import asyncio
from datetime import datetime, timedelta

import structlog

from app.tasks.async_utils import run_async
from app.tasks.celery_app import celery_app
from app.whatsapp.client import create_healthline_main_client

logger = structlog.get_logger()


@celery_app.task(bind=True, max_retries=3)
def send_appointment_reminder(self, patient_phone: str, appointment_time_iso: str, doctor_name: str, provider_phone_number_id: str = ""):
    try:
        appointment_time = datetime.fromisoformat(appointment_time_iso)
        message = (
            f"⏰ Reminder: You have an appointment with {doctor_name} "
            f"on {appointment_time.strftime('%d %b %Y at %I:%M %p')}.\n\n"
            f"Please arrive 15 minutes early. Reply CANCEL to cancel."
        )

        # Use provider's WABA if available, otherwise HealthLine main
        if provider_phone_number_id:
            # In production, resolve provider access token from DB
            from app.config import settings
            client = create_healthline_main_client()
        else:
            client = create_healthline_main_client()

        run_async(client.send_text(patient_phone, message))
        logger.info("appointment_reminder_sent", phone=patient_phone)
    except Exception as exc:
        logger.error("appointment_reminder_failed", phone=patient_phone, error=str(exc))
        raise self.retry(exc=exc, countdown=60)


@celery_app.task(bind=True, max_retries=3)
def send_medication_reminder(self, patient_phone: str, medicine_name: str, dosage: str):
    try:
        message = (
            f"💊 Medication Reminder\n\n"
            f"Take {medicine_name} - {dosage}\n\n"
            f"Stay healthy! ✅"
        )
        client = create_healthline_main_client()
        run_async(client.send_text(patient_phone, message))
        logger.info("medication_reminder_sent", phone=patient_phone)
    except Exception as exc:
        logger.error("medication_reminder_failed", phone=patient_phone, error=str(exc))
        raise self.retry(exc=exc, countdown=60)


@celery_app.task
def schedule_appointment_reminders(appointment_id: str, patient_phone: str, scheduled_at_iso: str, doctor_name: str, provider_phone_number_id: str = ""):
    scheduled_at = datetime.fromisoformat(scheduled_at_iso)

    # 24 hours before
    reminder_24h = scheduled_at - timedelta(hours=24)
    if reminder_24h > datetime.utcnow():
        send_appointment_reminder.apply_async(
            args=[patient_phone, scheduled_at_iso, doctor_name, provider_phone_number_id],
            eta=reminder_24h,
        )

    # 2 hours before
    reminder_2h = scheduled_at - timedelta(hours=2)
    if reminder_2h > datetime.utcnow():
        send_appointment_reminder.apply_async(
            args=[patient_phone, scheduled_at_iso, doctor_name, provider_phone_number_id],
            eta=reminder_2h,
        )

    logger.info("appointment_reminders_scheduled", appointment_id=appointment_id)
