import uuid
from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import Boolean, Column, DateTime, Enum, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class AmbulanceStatus(str, PyEnum):
    AVAILABLE = "available"
    DISPATCHED = "dispatched"
    EN_ROUTE = "en_route"
    ON_SCENE = "on_scene"
    TRANSPORTING = "transporting"
    AT_HOSPITAL = "at_hospital"
    OFF_DUTY = "off_duty"
    MAINTENANCE = "maintenance"


class AmbulanceType(str, PyEnum):
    BASIC = "basic"
    ADVANCED = "advanced"
    ICU = "icu"
    NEONATAL = "neonatal"
    MORTUARY = "mortuary"


class Ambulance(Base):
    __tablename__ = "ambulances"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    provider_id = Column(
        UUID(as_uuid=True),
        ForeignKey("providers.id", ondelete="CASCADE"),
        nullable=False,
    )

    vehicle_number = Column(String(20), nullable=False, index=True)
    vehicle_type = Column(Enum(AmbulanceType, name="ambulance_type", values_callable=lambda obj: [item.value for item in obj]), default=AmbulanceType.BASIC)
    status = Column(Enum(AmbulanceStatus, name="ambulance_status", values_callable=lambda obj: [item.value for item in obj]), default=AmbulanceStatus.AVAILABLE)

    # Driver info
    driver_name = Column(String(255), nullable=True)
    driver_phone = Column(String(20), nullable=True)
    driver_license = Column(String(50), nullable=True)

    # Equipment
    equipment = Column(Text, nullable=True)
    oxygen_available = Column(Boolean, default=False)

    # Location
    current_latitude = Column(Float, nullable=True)
    current_longitude = Column(Float, nullable=True)
    last_location_updated_at = Column(DateTime, nullable=True)

    # Base location
    base_latitude = Column(Float, nullable=True)
    base_longitude = Column(Float, nullable=True)

    # Dispatch info
    current_patient_id = Column(UUID(as_uuid=True), ForeignKey("patients.id"), nullable=True)
    dispatch_time = Column(DateTime, nullable=True)
    eta_minutes = Column(Integer, nullable=True)

    # Soft delete
    is_deleted = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    provider = relationship("Provider", back_populates="ambulances")
