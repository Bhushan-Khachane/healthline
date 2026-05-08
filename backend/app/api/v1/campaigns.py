from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.auth import get_current_user
from app.database import get_db
from app.middleware.feature_flags import require_subscription_tier
from app.models.provider import SubscriptionTier
from app.services.campaign_service import campaign_service
from app.tasks.campaign_tasks import send_campaign

logger = structlog.get_logger()

router = APIRouter(prefix="/campaigns", tags=["campaigns"])


@router.post("", response_model=Dict[str, Any])
async def create_campaign(
    payload: Dict[str, Any],
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    _=Depends(require_subscription_tier(SubscriptionTier.GROWTH)),
):
    """Create a new broadcast campaign (Growth+ only)."""
    provider_id = UUID(current_user["user_id"])

    name = payload.get("name")
    campaign_type = payload.get("campaign_type")
    target_segment = payload.get("target_segment", {})
    message_template = payload.get("message_template")
    schedule_at_iso = payload.get("schedule_at")

    if not name or not campaign_type or not message_template:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="name, campaign_type, and message_template are required",
        )

    schedule_at = None
    if schedule_at_iso:
        schedule_at = datetime.fromisoformat(schedule_at_iso)

    campaign = await campaign_service.create_campaign(
        db=db,
        provider_id=provider_id,
        name=name,
        campaign_type=campaign_type,
        target_segment=target_segment,
        message_template=message_template,
        schedule_at=schedule_at,
    )

    # If scheduled for future, queue Celery task
    if schedule_at and schedule_at > datetime.utcnow():
        send_campaign.apply_async(
            args=[str(campaign.id)],
            eta=schedule_at,
        )
        logger.info("campaign_scheduled", campaign_id=str(campaign.id), eta=schedule_at_iso)

    return {
        "id": str(campaign.id),
        "name": campaign.name,
        "status": campaign.status,
        "scheduled_at": schedule_at_iso,
    }


@router.get("", response_model=Dict[str, Any])
async def list_campaigns(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """List campaigns for the current provider."""
    provider_id = UUID(current_user["user_id"])
    campaigns = await campaign_service.get_provider_campaigns(
        db, provider_id, limit=limit, offset=offset
    )
    return {
        "total": len(campaigns),
        "campaigns": [
            {
                "id": str(c.id),
                "name": c.name,
                "type": c.campaign_type,
                "status": c.status,
                "sent_count": c.sent_count,
                "scheduled_at": c.scheduled_at.isoformat() if c.scheduled_at else None,
                "created_at": c.created_at.isoformat() if c.created_at else None,
            }
            for c in campaigns
        ],
    }


@router.post("/{campaign_id}/send")
async def trigger_campaign_send(
    campaign_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    _=Depends(require_subscription_tier(SubscriptionTier.GROWTH)),
):
    """Trigger sending a campaign immediately."""
    provider_id = UUID(current_user["user_id"])
    campaigns = await campaign_service.get_provider_campaigns(db, provider_id)
    campaign = next((c for c in campaigns if c.id == campaign_id), None)

    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    send_campaign.delay(str(campaign_id))
    return {"status": "queued", "campaign_id": str(campaign_id)}


@router.get("/{campaign_id}/analytics")
async def get_campaign_analytics(
    campaign_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get delivery and engagement analytics for a campaign."""
    provider_id = UUID(current_user["user_id"])
    campaigns = await campaign_service.get_provider_campaigns(db, provider_id)
    campaign = next((c for c in campaigns if c.id == campaign_id), None)

    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    analytics = await campaign_service.get_campaign_analytics(db, campaign_id)
    return analytics
