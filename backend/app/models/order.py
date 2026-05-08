import uuid
from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import Boolean, Column, DateTime, Enum, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class OrderStatus(str, PyEnum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    PROCESSING = "processing"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


class MedicineOrder(Base):
    __tablename__ = "medicine_orders"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id = Column(
        UUID(as_uuid=True),
        ForeignKey("patients.id", ondelete="CASCADE"),
        nullable=False,
    )
    provider_id = Column(
        UUID(as_uuid=True),
        ForeignKey("providers.id", ondelete="CASCADE"),
        nullable=False,
    )

    status = Column(Enum(OrderStatus, name="order_status", values_callable=lambda obj: [item.value for item in obj]), default=OrderStatus.PENDING)
    total_amount = Column(Float, default=0.0)
    delivery_address = Column(Text, nullable=True)
    delivery_notes = Column(Text, nullable=True)

    # Order items: [{"medicine_id": "...", "quantity": 2, "price": 100.0}]
    items = Column(JSON, default=list)

    # Prescription verification
    prescription_verified = Column(Boolean, default=False)
    prescription_url = Column(String(500), nullable=True)

    # Payment
    razorpay_order_id = Column(String(100), nullable=True, index=True)
    payment_link_id = Column(String(100), nullable=True, index=True)
    payment_status = Column(String(50), default="pending")

    # Soft delete
    is_deleted = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    patient = relationship("Patient", back_populates="orders")
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_id = Column(
        UUID(as_uuid=True),
        ForeignKey("medicine_orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    medicine_id = Column(
        UUID(as_uuid=True),
        ForeignKey("medicines.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    quantity = Column(Integer, nullable=False, default=1)
    unit_price = Column(Integer, nullable=False, default=0)  # in paise
    total_price = Column(Integer, nullable=False, default=0)  # in paise

    # Soft delete
    is_deleted = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    order = relationship("MedicineOrder", back_populates="items")
    medicine = relationship("Medicine", back_populates="order_items")
