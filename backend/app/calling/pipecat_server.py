"""
Standalone Pipecat WebSocket server for Exotel audio streaming.
Run: python -m app.calling.pipecat_server
"""
import uuid

import structlog
import uvicorn
from fastapi import FastAPI, WebSocket

from app.calling.call_engine import HealthLineCallEngine
from app.calling.language_profiles import LANGUAGE_PROFILES
from app.config import settings

logger = structlog.get_logger()

app = FastAPI(title="HealthLine Pipecat Server")


@app.get("/health")
async def health() -> dict:
    return {"status": "healthy", "service": "pipecat-server"}


async def _resolve_patient_context(patient_id: str) -> dict:
    """Resolve patient language and pending event from DB."""
    from sqlalchemy import desc, select

    from app.database import AsyncSessionLocal
    from app.models.call_log import CallLog
    from app.models.patient import Patient

    async with AsyncSessionLocal() as db:
        # 1. Load patient language
        patient_result = await db.execute(
            select(Patient).where(
                Patient.id == patient_id,
                Patient.is_deleted == False,
            )
        )
        patient = patient_result.scalar_one_or_none()

        lang_map = {
            "en": "en-IN",
            "hi": "hi-IN",
            "mr": "mr-IN",
            "ta": "ta-IN",
            "te": "te-IN",
            "kn": "kn-IN",
            "bn": "bn-IN",
            "gu": "gu-IN",
            "pa": "pa-IN",
            "hinglish": "hinglish",
        }
        if patient and patient.language:
            language_code = lang_map.get(
                patient.language.value, patient.language.value
            )
        else:
            language_code = "en-IN"

        name = patient.name if patient else "Patient"

        # 2. Find most recent pending/initiated call for this patient
        call_result = await db.execute(
            select(CallLog)
            .where(
                CallLog.patient_id == patient_id,
                CallLog.status.in_(["initiated", "ringing", "in-progress"]),
                CallLog.is_deleted == False,
            )
            .order_by(desc(CallLog.initiated_at))
            .limit(1)
        )
        call = call_result.scalar_one_or_none()
        event_type = call.event_type if call else "appointment_reminder"

        return {
            "language_code": language_code,
            "event_type": event_type,
            "name": name,
            "phone": patient.phone if patient else "",
            "patient_id": patient_id,
        }


@app.websocket("/ws/{patient_id}")
async def pipecat_websocket(websocket: WebSocket, patient_id: str):
    """Accept Exotel WebSocket connection and run Pipecat pipeline."""
    await websocket.accept()
    logger.info("exotel_websocket_accepted", patient_id=patient_id)

    try:
        ctx = await _resolve_patient_context(patient_id)
        language_code = ctx["language_code"]
        event_type = ctx["event_type"]

        from app.calling.call_scripts import get_script

        call_script = get_script(event_type, language_code, ctx)

        engine = HealthLineCallEngine(
            language_code=language_code,
            call_script=call_script,
            patient_context=ctx,
        )
        pipeline = await engine.build_pipeline(websocket)

        logger.info(
            "pipecat_pipeline_starting",
            patient_id=patient_id,
            language=language_code,
            event_type=event_type,
        )
        await pipeline.run()
    except Exception as e:
        logger.error("pipecat_pipeline_error", patient_id=patient_id, error=str(e))
    finally:
        logger.info("exotel_websocket_closed", patient_id=patient_id)


if __name__ == "__main__":
    uvicorn.run(
        "app.calling.pipecat_server:app",
        host=settings.pipecat_host,
        port=settings.pipecat_port,
        log_level="info",
    )
