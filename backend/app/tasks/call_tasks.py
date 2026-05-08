import asyncio
import random
from typing import Any, Dict

import structlog
from sqlalchemy import select

from app.calling.call_scripts import get_script
from app.calling.exotel_client import ExotelClient
from app.config import settings
from app.database import AsyncSessionLocal
from app.models.call_log import CallLog
from app.models.patient import Patient
from app.tasks.async_utils import run_async
from app.tasks.celery_app import celery_app

logger = structlog.get_logger()

exotel_client = ExotelClient()

LANGUAGE_MAP = {
    "en": "en-IN",
    "hi": "hi-IN",
    "mr": "mr-IN",
    "ta": "ta-IN",
    "te": "te-IN",
    "kn": "kn-IN",
    "bn": "bn-IN",
    "hinglish": "hinglish",
}


@celery_app.task(bind=True, max_retries=3)
def trigger_ai_call(self, patient_id: str, event_type: str, context: dict):
    """Trigger an outbound AI call for a patient."""
    try:
        run_async(_async_trigger_ai_call(patient_id, event_type, context))
    except Exception as exc:
        logger.error("trigger_ai_call_failed", patient_id=patient_id, error=str(exc))
        raise self.retry(exc=exc, countdown=60)


async def _async_trigger_ai_call(patient_id: str, event_type: str, context: dict):
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Patient).where(
                Patient.id == patient_id,
                Patient.is_deleted == False,
            )
        )
        patient = result.scalar_one_or_none()
        if not patient:
            logger.warning("patient_not_found", patient_id=patient_id)
            return

        language = patient.language.value if patient.language else "en-IN"
        language_code = LANGUAGE_MAP.get(language, language)

        patient_context = {
            "name": patient.name or "patient",
            "phone": patient.phone,
            **context,
        }

        call_script = get_script(event_type, language_code, patient_context)

        if settings.simulate_calls:
            call_sid = f"simulated-{patient_id}-{random.randint(1000, 9999)}"
            simulated_digits = random.choice(["1", "2", "3", ""])
            log = CallLog(
                call_sid=call_sid,
                patient_id=patient_id,
                event_type=event_type,
                language=language_code,
                status="simulated-completed",
                dtmf_responses=simulated_digits,
            )
            db.add(log)
            await db.commit()
            logger.info(
                "ai_call_simulated",
                call_sid=call_sid,
                patient_id=patient_id,
                event_type=event_type,
                language=language_code,
                digits=simulated_digits,
            )
            return

        pipeline_ws_url = (
            f"wss://api.healthline.in:{settings.pipecat_port}/ws/{patient_id}"
        )

        call_sid = await exotel_client.make_call(
            to_number=patient.phone,
            language=language_code,
            call_type=event_type,
            patient_context=patient_context,
            pipeline_ws_url=pipeline_ws_url,
        )

        log = CallLog(
            call_sid=call_sid,
            patient_id=patient_id,
            event_type=event_type,
            language=language_code,
            status="initiated",
        )
        db.add(log)
        await db.commit()

        logger.info(
            "ai_call_triggered",
            call_sid=call_sid,
            patient_id=patient_id,
            event_type=event_type,
            language=language_code,
        )


@celery_app.task(bind=True, max_retries=3)
def trigger_emergency_calls(self, patient_id: str, context: dict):
    """Call all emergency contacts simultaneously."""
    try:
        run_async(_async_trigger_emergency_calls(patient_id, context))
    except Exception as exc:
        logger.error("trigger_emergency_calls_failed", patient_id=patient_id, error=str(exc))
        raise self.retry(exc=exc, countdown=30)


async def _async_trigger_emergency_calls(patient_id: str, context: dict):
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Patient).where(
                Patient.id == patient_id,
                Patient.is_deleted == False,
            )
        )
        patient = result.scalar_one_or_none()
        if not patient:
            return

        contacts = patient.emergency_contacts or []
        if not contacts:
            logger.warning("no_emergency_contacts", patient_id=patient_id)
            return

        language = patient.language.value if patient.language else "en-IN"
        language_code = LANGUAGE_MAP.get(language, language)
        patient_context = {
            "name": patient.name or "patient",
            **context,
        }
        call_script = get_script("emergency_contact", language_code, patient_context)
        pipeline_ws_url = (
            f"wss://api.healthline.in:{settings.pipecat_port}/ws/{patient_id}"
        )

        tasks = []
        for contact in contacts:
            phone = contact.get("phone")
            if not phone:
                continue
            tasks.append(
                exotel_client.make_call(
                    to_number=phone,
                    language=language_code,
                    call_type="emergency_contact",
                    patient_context=patient_context,
                    pipeline_ws_url=pipeline_ws_url,
                )
            )

        call_sids = await asyncio.gather(*tasks, return_exceptions=True)
        for sid in call_sids:
            if isinstance(sid, Exception):
                logger.error("emergency_call_failed", error=str(sid))
            else:
                log = CallLog(
                    call_sid=sid,
                    patient_id=patient_id,
                    event_type="emergency_contact",
                    language=language_code,
                    status="initiated",
                )
                db.add(log)

        await db.commit()
        logger.info(
            "emergency_calls_triggered",
            patient_id=patient_id,
            contacts=len(tasks),
        )
