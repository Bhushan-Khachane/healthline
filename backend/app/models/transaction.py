import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import Column, DateTime, ForeignKey, Integer, Numeric, String, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    transaction_type = Column(String(50), nullable=False)  # pharmacy_order | lab_booking | telemedicine | ambulance
    provider_id = Column(
        UUID(as_uuid=True),
        ForeignKey("providers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    patient_id = Column(
        UUID(as_uuid=True),
        ForeignKey("patients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    gross_amount = Column(Integer, nullable=False)  # in paise
    commission_rate = Column(Numeric(5, 4), nullable=False)  # e.g. 0.0500 = 5%
    commission_amount = Column(Integer, nullable=False)  # in paise
    razorpay_order_id = Column(String(100), nullable=True)
    status = Column(String(20), nullable=False, default="pending")  # pending | completed | refunded
    settled_at = Column(DateTime, nullable=True)

    # Soft delete
    is_deleted = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    provider = relationship("Provider", back_populates="transactions")
    patient = relationship("Patient", back_populates="transactions")
