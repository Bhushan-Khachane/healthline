import uuid
from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class Consent(Base):
    __tablename__ = "consents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id = Column(
        UUID(as_uuid=True),
        ForeignKey("patients.id", ondelete="CASCADE"),
        nullable=False,
    )

    purpose = Column(String(100), nullable=False)  # data_storage, report_sharing, telemedicine, etc.
    description = Column(Text, nullable=True)
    granted = Column(Boolean, default=False)
    granted_at = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=True)
    withdrawn_at = Column(DateTime, nullable=True)
    withdrawn_reason = Column(Text, nullable=True)

    # Consent method
    consent_method = Column(String(50), default="whatsapp_button")  # whatsapp_button, dashboard, verbal
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(Text, nullable=True)

    # Soft delete
    is_deleted = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    patient = relationship("Patient", back_populates="consent_records")
