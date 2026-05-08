from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from uuid import UUID

import structlog

from app.tasks.celery_app import celery_app
from app.whatsapp.client import create_healthline_main_client

logger = structlog.get_logger()


class NotificationService:
    async def send_appointment_reminder(
        self, patient_phone: str, appointment_time: datetime, doctor_name: str
    ):
        message = (
            f"⏰ Reminder: You have an appointment with {doctor_name} "
            f"on {appointment_time.strftime('%d %b %Y at %I:%M %p')}.\n\n"
            f"Please arrive 15 minutes early. Reply CANCEL to cancel."
        )
        client = create_healthline_main_client()
        await client.send_text(patient_phone, message)

    async def send_medication_reminder(
        self,
        patient_phone: str,
        medicine_name: str,
        dosage: str,
    ):
        message = (
            f"💊 Medication Reminder\n\n"
            f"Take {medicine_name} - {dosage}\n\n"
            f"Stay healthy! ✅"
        )
        client = create_healthline_main_client()
        await client.send_text(patient_phone, message)

    async def send_ambulance_eta_update(
        self, patient_phone: str, eta_minutes: int, driver_name: str
    ):
        message = (
            f"🚑 Ambulance Update\n\n"
            f"Driver: {driver_name}\n"
            f"ETA: {eta_minutes} minutes\n\n"
            f"Stay calm, help is arriving."
        )
        client = create_healthline_main_client()
        await client.send_text(patient_phone, message)


notification_service = NotificationService()
