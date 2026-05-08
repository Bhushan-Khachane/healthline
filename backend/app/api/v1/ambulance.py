from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.ambulance import Ambulance
from app.services.ambulance_service import ambulance_service
from app.tasks.tracking_tasks import start_ambulance_tracking

router = APIRouter()


@router.post("/dispatch")
async def dispatch_ambulance(
    patient_id: UUID,
    latitude: float,
    longitude: float,
    db: AsyncSession = Depends(get_db),
):
    ambulances = await ambulance_service.find_nearest_ambulances(
        db, latitude, longitude, limit=3
    )
    if not ambulances:
        raise HTTPException(status_code=503, detail="No ambulances available")

    nearest = ambulances[0]
    dispatched = await ambulance_service.dispatch_ambulance(
        db, nearest.id, patient_id, latitude, longitude
    )
    if not dispatched:
        raise HTTPException(status_code=503, detail="Ambulance dispatch failed")

    # Start tracking
    # We need patient phone - get it from patient record
    from sqlalchemy import select
    from app.models.patient import Patient
    result = await db.execute(select(Patient).where(Patient.id == patient_id))
    patient = result.scalar_one_or_none()
    patient_phone = patient.phone if patient else ""

    start_ambulance_tracking.delay(
        ambulance_id=str(nearest.id),
        patient_phone=patient_phone,
    )

    return {
        "status": "dispatched",
        "ambulance_id": str(nearest.id),
        "vehicle_number": nearest.vehicle_number,
        "driver_name": nearest.driver_name,
        "driver_phone": nearest.driver_phone,
        "eta_minutes": 15,
    }


@router.get("/{ambulance_id}/location")
async def get_ambulance_location(ambulance_id: UUID, db: AsyncSession = Depends(get_db)):
    ambulance = await db.get(Ambulance, ambulance_id)
    if not ambulance:
        raise HTTPException(status_code=404, detail="Ambulance not found")
    return {
        "ambulance_id": str(ambulance_id),
        "latitude": ambulance.current_latitude,
        "longitude": ambulance.current_longitude,
        "status": ambulance.status.value if ambulance.status else None,
        "last_updated": ambulance.last_location_updated_at,
    }
