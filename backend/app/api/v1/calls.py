from typing import Any, Dict, List, Optional
from uuid import UUID

import structlog
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.calling.exotel_client import ExotelClient
from app.calling.whatsapp_call import WhatsAppCallHandler
from app.database import get_db
from app.middleware.feature_flags import check_feature_flag
from app.models.call_log import CallLog

logger = structlog.get_logger()

router = APIRouter(prefix="/calls", tags=["calls"])
exotel_client = ExotelClient()
whatsapp_call_handler = WhatsAppCallHandler()


# ------------------------------------------------------------------
# Exotel webhook
# ------------------------------------------------------------------
@router.post("/webhook/exotel")
async def exotel_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Receive Exotel call status callbacks."""
    payload = await request.json()
    logger.info("exotel_webhook_received", payload=payload)
    result = await exotel_client.handle_webhook(payload)
    return result


# ------------------------------------------------------------------
# WhatsApp calling webhook
# ------------------------------------------------------------------
@router.post("/webhook/whatsapp")
async def whatsapp_call_webhook(request: Request):
    """Receive WhatsApp Business Calling API events."""
    payload = await request.json()
    logger.info("whatsapp_call_webhook_received", payload=payload)
    # TODO: integrate with Meta WhatsApp Calling API events
    return {"status": "received"}


# ------------------------------------------------------------------
# Call history
# ------------------------------------------------------------------
@router.get("/{patient_id}/history")
async def get_call_history(
    patient_id: UUID,
    limit: int = 20,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
):
    """Return paginated call history for a patient."""
    result = await db.execute(
        select(CallLog)
        .where(
            CallLog.patient_id == patient_id,
            CallLog.is_deleted == False,
        )
        .order_by(desc(CallLog.created_at))
        .limit(limit)
        .offset(offset)
    )
    logs = result.scalars().all()
    return {
        "patient_id": str(patient_id),
        "total": len(logs),
        "calls": [
            {
                "call_sid": log.call_sid,
                "event_type": log.event_type,
                "language": log.language,
                "status": log.status,
                "duration_seconds": log.duration_seconds,
                "dtmf_responses": log.dtmf_responses,
                "recording_url": log.recording_url,
                "created_at": log.created_at.isoformat() if log.created_at else None,
            }
            for log in logs
        ],
    }


# ------------------------------------------------------------------
# Manual call trigger
# ------------------------------------------------------------------
@router.post("/trigger")
async def trigger_manual_call(
    request: Dict[str, Any],
    db: AsyncSession = Depends(get_db),
    _=Depends(check_feature_flag("enable_ai_calling")),
):
    """Manually trigger an AI call from provider dashboard."""
    patient_id = request.get("patient_id")
    event_type = request.get("event_type")
    context = request.get("context", {})

    if not patient_id or not event_type:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="patient_id and event_type are required",
        )

    from app.tasks.call_tasks import trigger_ai_call

    trigger_ai_call.delay(str(patient_id), event_type, context)
    logger.info("manual_call_triggered", patient_id=patient_id, event_type=event_type)
    return {"status": "queued", "patient_id": patient_id, "event_type": event_type}
