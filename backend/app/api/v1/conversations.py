from datetime import datetime
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.conversation import Conversation
from app.models.patient import Patient

router = APIRouter()


@router.get("/")
async def list_conversations(
    provider_id: Optional[UUID] = None,
    patient_id: Optional[UUID] = None,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
):
    query = select(Conversation).where(Conversation.is_deleted == False)

    if provider_id:
        query = query.where(Conversation.provider_id == provider_id)
    if patient_id:
        query = query.where(Conversation.patient_id == patient_id)

    query = query.order_by(desc(Conversation.created_at)).limit(limit)
    result = await db.execute(query)
    conversations = result.scalars().all()

    # Fetch patient names
    patient_ids = [c.patient_id for c in conversations]
    patient_result = await db.execute(
        select(Patient).where(Patient.id.in_(patient_ids))
    )
    patients = {p.id: p for p in patient_result.scalars().all()}

    return [
        {
            "id": str(c.id),
            "patient_id": str(c.patient_id),
            "patient_name": patients.get(c.patient_id, {}).name or "Unknown",
            "patient_phone": patients.get(c.patient_id, {}).phone or "",
            "last_message": c.content or "",
            "last_message_time": c.created_at.isoformat() if c.created_at else "",
            "unread_count": 0,
            "intent": c.intent,
        }
        for c in conversations
    ]


@router.get("/{conversation_id}")
async def get_conversation(
    conversation_id: UUID, db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Conversation).where(
            Conversation.id == conversation_id, Conversation.is_deleted == False
        )
    )
    conversation = result.scalar_one_or_none()
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation


@router.post("/{conversation_id}/escalate")
async def escalate_conversation(
    conversation_id: UUID, db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Conversation).where(
            Conversation.id == conversation_id, Conversation.is_deleted == False
        )
    )
    conversation = result.scalar_one_or_none()
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    # Mark escalation in metadata
    meta = dict(conversation.message_metadata or {})
    meta["escalated_to_human"] = True
    meta["escalated_at"] = datetime.utcnow().isoformat()
    conversation.message_metadata = meta
    conversation.agent_name = "human_handoff"

    await db.commit()

    return {
        "status": "escalated",
        "conversation_id": str(conversation_id),
        "message": "A human agent will take over this conversation shortly.",
    }
