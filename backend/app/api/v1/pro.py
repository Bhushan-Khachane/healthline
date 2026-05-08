from typing import Any, Dict, Optional
from uuid import UUID

import structlog
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.auth import get_current_user
from app.config import settings
from app.database import get_db
from app.middleware.feature_flags import check_feature_flag
from app.models.patient import Patient
from app.models.pro_subscription import ProSubscription
from app.services.health_score_service import health_score_engine
from app.services.payment_service import payment_service

logger = structlog.get_logger()

router = APIRouter(prefix="/pro", tags=["pro"])


@router.get("/plans")
async def get_pro_plans(
    _=Depends(check_feature_flag("enable_pro_subscriptions")),
):
    """Return available HealthLine Pro plans."""
    return {
        "individual_monthly": {"price": 249, "period": "month", "savings": 0},
        "individual_annual": {"price": 2299, "period": "year", "savings": 689},
        "family_monthly": {"price": 599, "period": "month", "savings": 0},
        "family_annual": {"price": 5499, "period": "year", "savings": 1689},
    }


@router.post("/subscribe")
async def subscribe_to_pro(
    payload: Dict[str, Any],
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    _=Depends(check_feature_flag("enable_pro_subscriptions")),
):
    """Create a Razorpay subscription for HealthLine Pro."""
    patient_id = current_user["user_id"]
    plan_type = payload.get("plan_type")

    if plan_type not in payment_service.PRO_PLANS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid plan_type",
        )

    subscription = await payment_service.create_patient_subscription(
        patient_id=patient_id,
        plan_type=plan_type,
    )
    if not subscription:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create subscription",
        )

    # Store in DB
    pro_sub = ProSubscription(
        patient_id=patient_id,
        plan_type=plan_type,
        razorpay_subscription_id=subscription.get("id"),
        razorpay_plan_id=subscription.get("plan_id"),
        status="pending",
    )
    db.add(pro_sub)
    await db.commit()

    return {
        "subscription_id": pro_sub.id,
        "razorpay_subscription_id": subscription.get("id"),
        "short_url": subscription.get("short_url"),
        "status": "pending",
    }


@router.get("/subscription")
async def get_pro_subscription(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get current patient's Pro subscription status."""
    from sqlalchemy import select

    patient_id = current_user["user_id"]
    result = await db.execute(
        select(ProSubscription).where(
            ProSubscription.patient_id == patient_id,
            ProSubscription.is_deleted == False,
        )
    )
    sub = result.scalar_one_or_none()
    if not sub:
        return {"is_pro": False, "plan": None}

    return {
        "is_pro": sub.status == "active",
        "plan": sub.plan_type,
        "status": sub.status,
        "starts_at": sub.starts_at.isoformat() if sub.starts_at else None,
        "ends_at": sub.ends_at.isoformat() if sub.ends_at else None,
    }


@router.post("/health-score/compute")
async def compute_health_score(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Compute health score for the current patient."""
    patient_id = current_user["user_id"]
    score = await health_score_engine.compute_score(patient_id)
    if not score:
        raise HTTPException(status_code=404, detail="Patient not found")
    return score


@router.get("/health-score/history")
async def get_health_score_history(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    limit: int = 12,
):
    """Get historical health scores for the current patient."""
    from sqlalchemy import desc, select

    patient_id = current_user["user_id"]
    from app.models.health_score import HealthScore

    result = await db.execute(
        select(HealthScore)
        .where(
            HealthScore.patient_id == patient_id,
            HealthScore.is_deleted == False,
        )
        .order_by(desc(HealthScore.computed_at))
        .limit(limit)
    )
    scores = result.scalars().all()
    return {
        "patient_id": patient_id,
        "scores": [
            {
                "score": s.score,
                "category": s.category,
                "breakdown": s.breakdown,
                "recommendations": s.recommendations,
                "computed_at": s.computed_at.isoformat() if s.computed_at else None,
            }
            for s in scores
        ],
    }
