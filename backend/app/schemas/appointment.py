from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.appointment import AppointmentStatus, AppointmentType


class AppointmentBase(BaseModel):
    patient_id: UUID
    doctor_name: Optional[str] = None
    specialty: Optional[str] = None
    scheduled_at: datetime
    duration_minutes: int = 30
    appointment_type: AppointmentType = AppointmentType.IN_PERSON
    fee: Optional[float] = None
    patient_notes: Optional[str] = None
    symptoms: Optional[str] = None


class AppointmentCreate(AppointmentBase):
    pass


class AppointmentUpdate(BaseModel):
    doctor_name: Optional[str] = None
    specialty: Optional[str] = None
    scheduled_at: Optional[datetime] = None
    duration_minutes: Optional[int] = None
    status: Optional[AppointmentStatus] = None
    appointment_type: Optional[AppointmentType] = None
    fee: Optional[float] = None
    patient_notes: Optional[str] = None
    symptoms: Optional[str] = None


class AppointmentResponse(AppointmentBase):
    id: UUID
    provider_id: UUID
    status: AppointmentStatus
    queue_number: Optional[int] = None
    checked_in_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    doctor_notes: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class SlotResponse(BaseModel):
    start_time: datetime
    end_time: datetime
    doctor_name: str
    specialty: Optional[str] = None
    fee: Optional[float] = None
    available: bool = True
