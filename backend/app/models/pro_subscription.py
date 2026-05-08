import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, String, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class ProSubscription(Base):
    __tablename__ = "pro_subscriptions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id = Column(
        UUID(as_uuid=True),
        ForeignKey("patients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    plan_type = Column(String(50), nullable=False)  # individual_monthly | individual_annual | family_monthly | family_annual
    razorpay_subscription_id = Column(String(100), nullable=True)
    razorpay_plan_id = Column(String(100), nullable=True)
    status = Column(String(20), nullable=False, default="pending")  # pending | active | cancelled | expired
    starts_at = Column(DateTime, nullable=True)
    ends_at = Column(DateTime, nullable=True)
    cancelled_at = Column(DateTime, nullable=True)

    # Soft delete
    is_deleted = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    patient = relationship("Patient", back_populates="pro_subscriptions")
