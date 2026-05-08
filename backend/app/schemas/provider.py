from datetime import datetime
from typing import Any, Dict, Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field

from app.models.provider import ProviderType, SubscriptionTier


class ProviderBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    provider_type: ProviderType
    legal_name: Optional[str] = None
    gstin: Optional[str] = None
    mci_registration: Optional[str] = None
    phone: str = Field(..., min_length=10, max_length=20)
    email: Optional[EmailStr] = None
    website: Optional[str] = None
    address_line1: Optional[str] = None
    address_line2: Optional[str] = None
    city: str = Field(..., min_length=1)
    state: str = Field(..., min_length=1)
    pincode: str = Field(..., min_length=6, max_length=10)
    country: str = "India"
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    whatsapp_number: Optional[str] = None
    hms_type: str = "healthline_native"
    hms_config: Dict[str, Any] = {}
    subscription_tier: SubscriptionTier = SubscriptionTier.FREE


class ProviderCreate(ProviderBase):
    password: str = Field(..., min_length=8)


class ProviderUpdate(BaseModel):
    name: Optional[str] = None
    legal_name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[EmailStr] = None
    website: Optional[str] = None
    address_line1: Optional[str] = None
    address_line2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    whatsapp_number: Optional[str] = None
    whatsapp_phone_number_id: Optional[str] = None
    whatsapp_access_token: Optional[str] = None
    whatsapp_app_secret: Optional[str] = None
    hms_type: Optional[str] = None
    hms_config: Optional[Dict[str, Any]] = None
    subscription_tier: Optional[SubscriptionTier] = None
    is_active: Optional[bool] = None


class ProviderResponse(ProviderBase):
    id: UUID
    is_active: bool
    is_verified: bool
    messages_sent_monthly: int
    ai_calls_monthly: int
    storage_used_mb: float
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    class Config:
        from_attributes = True


class ProviderLogin(BaseModel):
    phone: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
