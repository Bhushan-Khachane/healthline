import uuid
from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import Boolean, Column, DateTime, Enum, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class MedicineCategory(str, PyEnum):
    OTC = "otc"
    SCHEDULE_H = "schedule_h"
    SCHEDULE_H1 = "schedule_h1"
    PRESCRIPTION = "prescription"


class Medicine(Base):
    __tablename__ = "medicines"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    provider_id = Column(
        UUID(as_uuid=True),
        ForeignKey("providers.id", ondelete="CASCADE"),
        nullable=False,
    )

    name = Column(String(255), nullable=False)
    generic_name = Column(String(255), nullable=True)
    brand_name = Column(String(255), nullable=True)
    manufacturer = Column(String(255), nullable=True)
    category = Column(Enum(MedicineCategory, name="medicine_category", values_callable=lambda obj: [item.value for item in obj]), default=MedicineCategory.OTC)
    composition = Column(Text, nullable=True)
    form = Column(String(50), nullable=True)  # tablet, syrup, injection, etc.
    strength = Column(String(50), nullable=True)
    pack_size = Column(String(50), nullable=True)

    # Pricing
    mrp = Column(Float, nullable=True)
    selling_price = Column(Float, nullable=True)

    # Inventory
    stock_quantity = Column(Integer, default=0)
    is_available = Column(Boolean, default=True)
    last_synced_at = Column(DateTime, nullable=True)

    # External IDs
    external_ids = Column(JSON, default=dict)

    # Soft delete
    is_deleted = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    provider = relationship("Provider", back_populates="medicines")
    order_items = relationship("OrderItem", back_populates="medicine")
