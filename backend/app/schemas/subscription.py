from datetime import datetime
from typing import Any, Dict, Optional
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.provider import SubscriptionTier


class SubscriptionBase(BaseModel):
    tier: SubscriptionTier
    status: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    razorpay_subscription_id: Optional[str] = None
    features: Dict[str, Any] = {}
    usage: Dict[str, Any] = {}


class SubscriptionCreate(BaseModel):
    tier: SubscriptionTier
    months: int = Field(1, ge=1, le=12)


class SubscriptionUpdate(BaseModel):
    status: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    razorpay_subscription_id: Optional[str] = None
    features: Optional[Dict[str, Any]] = None
    usage: Optional[Dict[str, Any]] = None


class SubscriptionResponse(SubscriptionBase):
    id: UUID
    provider_id: UUID
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    class Config:
        from_attributes = True
