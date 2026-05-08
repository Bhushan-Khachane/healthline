import uuid
from datetime import datetime
from enum import Enum as PyEnum
from typing import List, Optional

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    Date,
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


class Gender(str, PyEnum):
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"
    PREFER_NOT_TO_SAY = "prefer_not_to_say"


class BloodGroup(str, PyEnum):
    A_POSITIVE = "A+"
    A_NEGATIVE = "A-"
    B_POSITIVE = "B+"
    B_NEGATIVE = "B-"
    AB_POSITIVE = "AB+"
    AB_NEGATIVE = "AB-"
    O_POSITIVE = "O+"
    O_NEGATIVE = "O-"


class Language(str, PyEnum):
    EN = "en"
    HI = "hi"
    MR = "mr"
    TA = "ta"
    TE = "te"
    KN = "kn"
    BN = "bn"
    HINGLISH = "hinglish"


class Patient(Base):
    __tablename__ = "patients"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    provider_id = Column(
        UUID(as_uuid=True),
        ForeignKey("providers.id", ondelete="CASCADE"),
        nullable=False,
    )
    phone = Column(String(20), nullable=False, index=True)
    name = Column(String(255), nullable=True)
    email = Column(String(255), nullable=True)
    date_of_birth = Column(Date, nullable=True)
    gender = Column(Enum(Gender, name="gender", values_callable=lambda obj: [item.value for item in obj]), nullable=True)
    blood_group = Column(Enum(BloodGroup, name="blood_group", values_callable=lambda obj: [item.value for item in obj]), nullable=True)
    language = Column(Enum(Language, name="language", values_callable=lambda obj: [item.value for item in obj]), default=Language.EN)

    # Health Profile
    height_cm = Column(Float, nullable=True)
    weight_kg = Column(Float, nullable=True)
    allergies = Column(JSON, default=list)
    chronic_conditions = Column(JSON, default=list)
    current_medications = Column(JSON, default=list)
    emergency_contacts = Column(JSON, default=list)

    # Location
    address = Column(Text, nullable=True)
    city = Column(String(100), nullable=True)
    state = Column(String(100), nullable=True)
    pincode = Column(String(10), nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)

    # Health Wallet
    health_wallet_data = Column(JSON, default=dict)
    health_wallet_embedding = Column(Vector(768), nullable=True)

    # Subscription
    is_pro = Column(Boolean, default=False)
    pro_expires_at = Column(DateTime, nullable=True)
    family_members = Column(JSON, default=list)

    # Consent
    consent_granted = Column(Boolean, default=False)
    consent_granted_at = Column(DateTime, nullable=True)

    # Soft delete
    is_deleted = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    provider = relationship("Provider", back_populates="patients")
    appointments = relationship("Appointment", back_populates="patient")
    prescriptions = relationship("Prescription", back_populates="patient")
    lab_reports = relationship("LabReport", back_populates="patient")
    conversations = relationship("Conversation", back_populates="patient")
    consent_records = relationship("Consent", back_populates="patient")
    orders = relationship("MedicineOrder", back_populates="patient")
    call_logs = relationship("CallLog", back_populates="patient")
    health_scores = relationship("HealthScore", back_populates="patient")
    family_memberships = relationship("FamilyMember", back_populates="patient")
    family_groups_admin = relationship("FamilyGroup", back_populates="admin_patient")
    abha_links = relationship("ABHALink", back_populates="patient")
    pro_subscriptions = relationship("ProSubscription", back_populates="patient")
    transactions = relationship("Transaction", back_populates="patient")
    notification_logs = relationship("NotificationLog", back_populates="patient")
    corporate_memberships = relationship("CorporateEmployee", back_populates="patient")
