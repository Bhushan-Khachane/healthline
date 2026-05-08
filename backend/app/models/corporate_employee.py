import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, String, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class CorporateEmployee(Base):
    __tablename__ = "corporate_employees"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    corporate_id = Column(
        UUID(as_uuid=True),
        ForeignKey("corporate_accounts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    patient_id = Column(
        UUID(as_uuid=True),
        ForeignKey("patients.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    employee_id = Column(String(50), nullable=False)
    phone = Column(String(20), nullable=False)
    email = Column(String(255), nullable=True)
    enrolled_at = Column(DateTime, default=datetime.utcnow)
    consent_given = Column(Boolean, default=False)
    whatsapp_invite_sent = Column(Boolean, default=False)
    whatsapp_invite_sent_at = Column(DateTime, nullable=True)

    # Soft delete
    is_deleted = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    corporate = relationship("CorporateAccount", back_populates="employees")
    patient = relationship("Patient", back_populates="corporate_memberships")
