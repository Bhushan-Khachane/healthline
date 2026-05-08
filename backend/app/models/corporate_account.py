import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, String, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class CorporateAccount(Base):
    __tablename__ = "corporate_accounts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_name = Column(String(255), nullable=False)
    gstin = Column(String(15), nullable=True)
    hr_contact_email = Column(String(255), nullable=False)
    hr_contact_phone = Column(String(20), nullable=True)
    employee_count = Column(Integer, default=0)
    subscription_tier = Column(String(50), nullable=False, default="wellness_basic")
    per_employee_rate = Column(Integer, default=0)  # paise/month
    billing_cycle = Column(String(20), default="monthly")
    razorpay_subscription_id = Column(String(100), nullable=True)
    status = Column(String(20), default="active")

    # Soft delete
    is_deleted = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    employees = relationship("CorporateEmployee", back_populates="corporate")
