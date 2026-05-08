import uuid
from datetime import datetime
from enum import Enum as PyEnum
from typing import List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class ProviderType(str, PyEnum):
    CLINIC = "clinic"
    HOSPITAL = "hospital"
    PHARMACY = "pharmacy"
    AMBULANCE = "ambulance"
    DIAGNOSTIC = "diagnostic"
    MULTI = "multi"


class SubscriptionTier(str, PyEnum):
    FREE = "free"
    GROWTH = "growth"
    SCALE = "scale"
    ENTERPRISE = "enterprise"


class Provider(Base):
    __tablename__ = "providers"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    provider_type = Column(Enum(ProviderType, name="provider_type", values_callable=lambda obj: [item.value for item in obj]), nullable=False)
    legal_name = Column(String(255), nullable=True)
    gstin = Column(String(15), nullable=True, index=True)
    mci_registration = Column(String(50), nullable=True)
    phone = Column(String(20), nullable=False, index=True)
    email = Column(String(255), nullable=True)
    website = Column(String(255), nullable=True)

    # Address
    address_line1 = Column(String(255), nullable=True)
    address_line2 = Column(String(255), nullable=True)
    city = Column(String(100), nullable=False, index=True)
    state = Column(String(100), nullable=False)
    pincode = Column(String(10), nullable=False)
    country = Column(String(50), default="India")
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)

    # WhatsApp (multi-WABA support)
    whatsapp_business_account_id = Column(String(50), nullable=True)
    whatsapp_phone_number_id = Column(String(50), nullable=True, index=True)
    whatsapp_number = Column(String(20), nullable=True)
    whatsapp_access_token = Column(Text, nullable=True)
    whatsapp_app_secret = Column(Text, nullable=True)
    whatsapp_verified = Column(Boolean, default=False)

    # HMS Integration
    hms_type = Column(String(50), default="healthline_native")
    hms_config = Column(JSON, default=dict)

    # Subscription
    subscription_tier = Column(Enum(SubscriptionTier, name="subscription_tier", values_callable=lambda obj: [item.value for item in obj]), default=SubscriptionTier.FREE)
    subscription_expires_at = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)

    # Usage Tracking
    messages_sent_monthly = Column(Integer, default=0)
    ai_calls_monthly = Column(Integer, default=0)
    storage_used_mb = Column(Float, default=0.0)

    # Soft delete
    is_deleted = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    patients = relationship("Patient", back_populates="provider")
    appointments = relationship("Appointment", back_populates="provider")
    medicines = relationship("Medicine", back_populates="provider")
    ambulances = relationship("Ambulance", back_populates="provider")
    campaigns = relationship("Campaign", back_populates="provider")
    transactions = relationship("Transaction", back_populates="provider")
