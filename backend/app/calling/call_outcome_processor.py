from datetime import datetime
from typing import Optional

import structlog
from sqlalchemy import select

from app.database import AsyncSessionLocal
from app.models.call_log import CallLog

logger = structlog.get_logger()


async def process_outcome(
    call_sid: str,
    language: str,
    call_type: str,
    status: str,
    duration: int,
    digits: str,
    recording_url: str,
) -> None:
    """Persist call outcome and trigger next actions."""
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(CallLog).where(CallLog.call_sid == call_sid)
        )
        log = result.scalar_one_or_none()

        if not log:
            logger.warning("call_log_not_found", call_sid=call_sid)
            return

        log.status = status
        log.duration_seconds = duration
        log.dtmf_responses = digits
        log.recording_url = recording_url
        log.completed_at = datetime.utcnow()

        await db.commit()
        logger.info(
            "call_outcome_processed",
            call_sid=call_sid,
            status=status,
            duration=duration,
            digits=digits,
        )

        # Trigger next actions based on outcome
        actions = _determine_next_actions(status, digits, call_type)
        for action in actions:
            await _execute_action(action, log, db)


def _determine_next_actions(status: str, digits: str, call_type: str) -> list[str]:
    actions = []
    if status == "completed" and "1" in digits:
        actions.append("confirm_in_db")
    elif status == "completed" and "2" in digits:
        actions.append("cancel_in_db")
    elif status == "completed" and "3" in digits:
        actions.append("schedule_reschedule")
    elif status in ("no-answer", "busy", "failed"):
        actions.append("fallback_whatsapp")
    return actions


async def _execute_action(action: str, log: CallLog, db) -> None:
    if action == "confirm_in_db":
        if log.event_type in ("appointment_reminder", "appointment_reminder_48h", "appointment_reminder_2h"):
            from app.models.appointment import Appointment
            from app.models.patient import Patient
            from app.whatsapp.client import create_healthline_main_client
            from sqlalchemy import desc, select

            # Find the most recent pending appointment for this patient
            result = await db.execute(
                select(Appointment)
                .where(
                    Appointment.patient_id == log.patient_id,
                    Appointment.status == "pending",
                    Appointment.is_deleted == False,
                )
                .order_by(desc(Appointment.scheduled_at))
                .limit(1)
            )
            appt = result.scalar_one_or_none()
            if appt:
                appt.status = "confirmed"
                await db.commit()
                logger.info("appointment_confirmed_via_call", appointment_id=str(appt.id))
            # Send WhatsApp confirmation
            result = await db.execute(
                select(Patient).where(Patient.id == log.patient_id)
            )
            patient = result.scalar_one_or_none()
            if patient and patient.phone:
                client = create_healthline_main_client()
                try:
                    await client.send_text(
                        patient.phone,
                        "Thank you for confirming your appointment. We look forward to seeing you!",
                    )
                except Exception as e:
                    logger.error("confirm_whatsapp_failed", error=str(e))
    elif action == "cancel_in_db":
        if log.event_type in ("appointment_reminder", "appointment_reminder_48h", "appointment_reminder_2h"):
            from app.models.appointment import Appointment
            from app.models.patient import Patient
            from app.whatsapp.client import create_healthline_main_client
            from sqlalchemy import desc, select

            result = await db.execute(
                select(Appointment)
                .where(
                    Appointment.patient_id == log.patient_id,
                    Appointment.status == "pending",
                    Appointment.is_deleted == False,
                )
                .order_by(desc(Appointment.scheduled_at))
                .limit(1)
            )
            appt = result.scalar_one_or_none()
            if appt:
                appt.status = "cancelled"
                await db.commit()
                logger.info("appointment_cancelled_via_call", appointment_id=str(appt.id))
            result = await db.execute(
                select(Patient).where(Patient.id == log.patient_id)
            )
            patient = result.scalar_one_or_none()
            if patient and patient.phone:
                client = create_healthline_main_client()
                try:
                    await client.send_text(
                        patient.phone,
                        "Your appointment has been cancelled. Reply BOOK to reschedule or call us.",
                    )
                except Exception as e:
                    logger.error("cancel_whatsapp_failed", error=str(e))
    elif action == "schedule_reschedule":
        from app.models.patient import Patient
        from app.whatsapp.client import create_healthline_main_client

        result = await db.execute(
            select(Patient).where(Patient.id == log.patient_id)
        )
        patient = result.scalar_one_or_none()
        if patient and patient.phone:
            client = create_healthline_main_client()
            try:
                await client.send_text(
                    patient.phone,
                    "We noticed you'd like to reschedule. Please reply with your preferred date and time, or type HELP to speak with our team.",
                )
            except Exception as e:
                logger.error("reschedule_whatsapp_failed", error=str(e))
    elif action == "fallback_whatsapp":
        from app.models.patient import Patient
        from app.whatsapp.client import create_healthline_main_client

        result = await db.execute(
            select(Patient).where(Patient.id == log.patient_id)
        )
        patient = result.scalar_one_or_none()
        if patient and patient.phone:
            client = create_healthline_main_client()
            try:
                await client.send_text(
                    patient.phone,
                    "We tried calling you but couldn't reach you. Please reply here or call us back at your earliest convenience.",
                )
            except Exception as e:
                logger.error("fallback_whatsapp_failed", error=str(e))
