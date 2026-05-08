from datetime import datetime
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.appointment import (
    AppointmentCreate,
    AppointmentResponse,
    AppointmentUpdate,
    SlotResponse,
)
from app.services.appointment_service import appointment_service
from app.services.hms_adapter import HMSAdapterFactory

router = APIRouter()


@router.post("/", response_model=AppointmentResponse, status_code=status.HTTP_201_CREATED)
async def create_appointment(
    appointment: AppointmentCreate, db: AsyncSession = Depends(get_db)
):
    """Create an appointment via API.

    Routes through HMS adapter if provider has one configured,
    otherwise uses native HealthLine booking.
    """
    from app.models.provider import Provider
    from sqlalchemy import select

    provider_id = appointment.provider_id
    if not provider_id:
        raise HTTPException(status_code=400, detail="provider_id is required")

    provider = await db.execute(
        select(Provider).where(Provider.id == provider_id, Provider.is_deleted == False)
    )
    provider = provider.scalar_one_or_none()
    if not provider:
        raise HTTPException(status_code=404, detail="Provider not found")

    # Route through HMS adapter if configured
    hms_type = provider.hms_type or "healthline_native"
    if hms_type != "healthline_native":
        hms = HMSAdapterFactory.get_adapter(hms_type)
        booked = await hms.book_appointment(
            provider_id=provider_id,
            patient_id=appointment.patient_id,
            scheduled_at=appointment.scheduled_at,
            specialty=appointment.specialty,
        )
        if not booked:
            raise HTTPException(status_code=502, detail="HMS booking failed")
        # Sync back to local DB
        appt = await appointment_service.create_appointment(db, provider_id, appointment)
        return appt

    # Native HealthLine booking
    appt = await appointment_service.create_appointment(db, provider_id, appointment)
    return appt


@router.get("/{appointment_id}", response_model=AppointmentResponse)
async def get_appointment(appointment_id: UUID, db: AsyncSession = Depends(get_db)):
    appointment = await appointment_service.get_appointment(db, appointment_id)
    if not appointment:
        raise HTTPException(status_code=404, detail="Appointment not found")
    return appointment


@router.put("/{appointment_id}", response_model=AppointmentResponse)
async def update_appointment(
    appointment_id: UUID, appointment: AppointmentUpdate, db: AsyncSession = Depends(get_db)
):
    updated = await appointment_service.update_appointment(db, appointment_id, appointment)
    if not updated:
        raise HTTPException(status_code=404, detail="Appointment not found")
    return updated


@router.delete("/{appointment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def cancel_appointment(appointment_id: UUID, db: AsyncSession = Depends(get_db)):
    cancelled = await appointment_service.cancel_appointment(db, appointment_id)
    if not cancelled:
        raise HTTPException(status_code=404, detail="Appointment not found")
    return None


@router.get("/slots/available", response_model=List[SlotResponse])
async def get_available_slots(
    provider_id: UUID,
    specialty: Optional[str] = None,
    date: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    parsed_date = None
    if date:
        try:
            parsed_date = datetime.fromisoformat(date)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format. Use ISO format.")

    hms = HMSAdapterFactory.get_adapter("healthline_native")
    slots = await hms.get_available_slots(
        provider_id=provider_id,
        specialty=specialty,
        date=parsed_date,
    )
    return slots
