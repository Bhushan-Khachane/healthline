import uuid
from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import (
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


class AppointmentStatus(str, PyEnum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CHECKED_IN = "checked_in"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    NO_SHOW = "no_show"
    RESCHEDULED = "rescheduled"


class AppointmentType(str, PyEnum):
    IN_PERSON = "in_person"
    TELEMEDICINE = "telemedicine"
    HOME_VISIT = "home_visit"


class Appointment(Base):
    __tablename__ = "appointments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    provider_id = Column(
        UUID(as_uuid=True),
        ForeignKey("providers.id", ondelete="CASCADE"),
        nullable=False,
    )
    patient_id = Column(
        UUID(as_uuid=True),
        ForeignKey("patients.id", ondelete="CASCADE"),
        nullable=False,
    )
    doctor_name = Column(String(255), nullable=True)
    specialty = Column(String(100), nullable=True)

    scheduled_at = Column(DateTime, nullable=False)
    duration_minutes = Column(Integer, default=30)
    status = Column(Enum(AppointmentStatus, name="appointment_status", values_callable=lambda obj: [item.value for item in obj]), default=AppointmentStatus.PENDING)
    appointment_type = Column(Enum(AppointmentType, name="appointment_type", values_callable=lambda obj: [item.value for item in obj]), default=AppointmentType.IN_PERSON)
    fee = Column(Float, nullable=True)

    # Queue management
    queue_number = Column(Integer, nullable=True)
    checked_in_at = Column(DateTime, nullable=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)

    # Notes
    patient_notes = Column(Text, nullable=True)
    doctor_notes = Column(Text, nullable=True)
    symptoms = Column(Text, nullable=True)

    # HMS reference
    external_hms_id = Column(String(100), nullable=True)

    # Reminders
    reminder_24h_sent = Column(Boolean, default=False)
    reminder_2h_sent = Column(Boolean, default=False)
    no_show_nudge_sent = Column(Boolean, default=False)

    # Soft delete
    is_deleted = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    provider = relationship("Provider", back_populates="appointments")
    patient = relationship("Patient", back_populates="appointments")
