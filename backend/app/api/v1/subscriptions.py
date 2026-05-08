import json
from typing import Any, Dict
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.auth import get_current_user
from app.database import get_db
from app.models.provider import Provider, SubscriptionTier
from app.models.subscription import Subscription, SubscriptionStatus
from app.schemas.subscription import SubscriptionCreate, SubscriptionResponse
from app.services.payment_service import payment_service

router = APIRouter()


@router.post(
    "/create", response_model=SubscriptionResponse, status_code=status.HTTP_201_CREATED
)
async def create_subscription(
    data: SubscriptionCreate,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    provider_id = UUID(current_user["user_id"])
    result = await db.execute(
        select(Provider).where(Provider.id == provider_id, Provider.is_deleted == False)
    )
    provider = result.scalar_one_or_none()
    if not provider:
        raise HTTPException(status_code=404, detail="Provider not found")

    # Prevent duplicate active subscriptions for the same tier
    existing = await db.execute(
        select(Subscription).where(
            Subscription.provider_id == provider_id,
            Subscription.tier == data.tier,
            Subscription.status.in_([SubscriptionStatus.ACTIVE, SubscriptionStatus.TRIAL]),
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=409, detail="Active subscription already exists for this tier"
        )

    razorpay_sub = await payment_service.create_razorpay_subscription(
        provider_id=str(provider_id),
        tier=data.tier,
        months=data.months,
    )
    if not razorpay_sub:
        raise HTTPException(
            status_code=502, detail="Failed to create subscription with Razorpay"
        )

    subscription = Subscription(
        provider_id=provider_id,
        tier=data.tier,
        status=SubscriptionStatus.PENDING,
        razorpay_subscription_id=razorpay_sub.get("id"),
        razorpay_plan_id=razorpay_sub.get("plan_id"),
        features=payment_service.get_feature_limits(data.tier),
        usage={
            "messages_used": provider.messages_sent_monthly or 0,
            "ai_calls_used": provider.ai_calls_monthly or 0,
            "storage_used_mb": provider.storage_used_mb or 0.0,
            "patients_count": 0,
        },
    )
    db.add(subscription)
    await db.commit()
    await db.refresh(subscription)
    return subscription


@router.post("/webhook")
async def subscription_webhook(
    request: Request, db: AsyncSession = Depends(get_db)
):
    body = await request.body()
    signature = request.headers.get("x-razorpay-signature", "")
    if not payment_service.verify_webhook_signature(body, signature):
        raise HTTPException(status_code=400, detail="Invalid signature")

    payload = json.loads(body)
    event = payload.get("event")
    entity = payload.get("payload", {}).get("subscription", {}).get("entity", {})

    result = await payment_service.handle_subscription_webhook(db, event, entity)
    return {"status": "ok", "event": event, "result": result}


@router.get("/current", response_model=SubscriptionResponse)
async def get_current_subscription(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    provider_id = UUID(current_user["user_id"])
    result = await db.execute(
        select(Subscription)
        .where(
            Subscription.provider_id == provider_id,
            Subscription.status.in_([SubscriptionStatus.ACTIVE, SubscriptionStatus.TRIAL]),
        )
        .order_by(Subscription.created_at.desc())
    )
    subscription = result.scalars().first()
    if not subscription:
        raise HTTPException(status_code=404, detail="No active subscription found")
    return subscription


@router.get("/usage")
async def get_subscription_usage(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    provider_id = UUID(current_user["user_id"])
    result = await db.execute(
        select(Subscription)
        .where(
            Subscription.provider_id == provider_id,
            Subscription.status.in_([SubscriptionStatus.ACTIVE, SubscriptionStatus.TRIAL]),
        )
        .order_by(Subscription.created_at.desc())
    )
    subscription = result.scalars().first()

    provider_result = await db.execute(
        select(Provider).where(Provider.id == provider_id, Provider.is_deleted == False)
    )
    provider = provider_result.scalar_one_or_none()

    if subscription:
        limits = payment_service.get_feature_limits(subscription.tier)
        usage = subscription.usage or {}
    else:
        tier = provider.subscription_tier if provider else SubscriptionTier.FREE
        limits = payment_service.get_feature_limits(tier)
        usage = {
            "messages_used": getattr(provider, "messages_sent_monthly", 0),
            "ai_calls_used": getattr(provider, "ai_calls_monthly", 0),
            "storage_used_mb": getattr(provider, "storage_used_mb", 0.0),
            "patients_count": 0,
        }

    return {
        "tier": (
            subscription.tier.value
            if subscription
            else (provider.subscription_tier.value if provider else "free")
        ),
        "limits": limits,
        "usage": usage,
        "razorpay_subscription_id": (
            subscription.razorpay_subscription_id if subscription else None
        ),
    }
