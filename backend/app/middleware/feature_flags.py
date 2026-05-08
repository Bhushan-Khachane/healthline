from datetime import datetime
from enum import Enum
from typing import Any, Dict
from uuid import UUID

from fastapi import Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.auth import get_current_user
from app.database import get_db
from app.models.patient import Patient
from app.models.provider import Provider, SubscriptionTier


class Feature(str, Enum):
    MESSAGES = "messages"
    AI_CALLS = "ai_calls"
    STORAGE = "storage"
    PATIENTS = "patients"


TIER_LIMITS = {
    SubscriptionTier.FREE: {
        Feature.MESSAGES: 500,
        Feature.AI_CALLS: 100,
        Feature.STORAGE: 1024,  # MB
        Feature.PATIENTS: 100,
    },
    SubscriptionTier.GROWTH: {
        Feature.MESSAGES: 5000,
        Feature.AI_CALLS: 1000,
        Feature.STORAGE: 10240,
        Feature.PATIENTS: 500,
    },
    SubscriptionTier.SCALE: {
        Feature.MESSAGES: 25000,
        Feature.AI_CALLS: 5000,
        Feature.STORAGE: 51200,
        Feature.PATIENTS: 2000,
    },
    SubscriptionTier.ENTERPRISE: {
        Feature.MESSAGES: -1,
        Feature.AI_CALLS: -1,
        Feature.STORAGE: -1,
        Feature.PATIENTS: -1,
    },
}


def require_subscription_tier(min_tier: SubscriptionTier):
    """Dependency factory that enforces a minimum subscription tier."""

    async def checker(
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

        tier_order = [
            SubscriptionTier.FREE,
            SubscriptionTier.GROWTH,
            SubscriptionTier.SCALE,
            SubscriptionTier.ENTERPRISE,
        ]
        current_index = tier_order.index(provider.subscription_tier)
        min_index = tier_order.index(min_tier)

        if current_index < min_index:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"This feature requires at least the {min_tier.value} tier",
            )

        if (
            provider.subscription_expires_at
            and provider.subscription_expires_at < datetime.utcnow()
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Subscription has expired. Please renew to continue.",
            )

        return provider

    return checker


def check_feature_flag(flag_name: str):
    """Dependency factory that checks a boolean feature flag from settings."""

    async def _check():
        from app.config import settings

        enabled = getattr(settings, flag_name, False)
        if not enabled:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Feature '{flag_name}' is currently disabled.",
            )

    return _check


def check_feature_limit(feature: Feature):
    """Dependency factory that checks per-feature usage limits."""

    async def _check(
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

        tier_limits = TIER_LIMITS.get(
            provider.subscription_tier, TIER_LIMITS[SubscriptionTier.FREE]
        )
        limit = tier_limits.get(feature, 0)

        if limit == -1:
            return provider

        usage = 0
        if feature == Feature.MESSAGES:
            usage = provider.messages_sent_monthly or 0
        elif feature == Feature.AI_CALLS:
            usage = provider.ai_calls_monthly or 0
        elif feature == Feature.STORAGE:
            usage = provider.storage_used_mb or 0.0
        elif feature == Feature.PATIENTS:
            count_result = await db.execute(
                select(func.count(Patient.id)).where(
                    Patient.provider_id == provider_id,
                    Patient.is_deleted == False,
                )
            )
            usage = count_result.scalar() or 0

        if usage >= limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"{feature.value} limit exceeded for your {provider.subscription_tier.value} plan. Upgrade to continue.",
            )

        return provider

    return _check
