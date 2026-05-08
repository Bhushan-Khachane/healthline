from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.patient import (
    HealthWalletUpdate,
    PatientCreate,
    PatientResponse,
    PatientUpdate,
)
from app.services.health_wallet_service import health_wallet_service
from app.models.patient import Patient
from sqlalchemy import select

router = APIRouter()


@router.post("/", response_model=PatientResponse, status_code=status.HTTP_201_CREATED)
async def create_patient(patient: PatientCreate, db: AsyncSession = Depends(get_db)):
    db_patient = Patient(
        provider_id=patient.provider_id,
        phone=patient.phone,
        name=patient.name,
        email=patient.email,
        date_of_birth=patient.date_of_birth,
        gender=patient.gender,
        blood_group=patient.blood_group,
        language=patient.language,
        height_cm=patient.height_cm,
        weight_kg=patient.weight_kg,
        allergies=patient.allergies,
        chronic_conditions=patient.chronic_conditions,
        current_medications=patient.current_medications,
        emergency_contacts=patient.emergency_contacts,
        address=patient.address,
        city=patient.city,
        state=patient.state,
        pincode=patient.pincode,
        latitude=patient.latitude,
        longitude=patient.longitude,
        health_wallet_data=patient.health_wallet_data,
        is_pro=patient.is_pro,
        family_members=patient.family_members,
        consent_granted=patient.consent_granted,
    )
    db.add(db_patient)
    await db.commit()
    await db.refresh(db_patient)
    return db_patient


@router.get("/{patient_id}", response_model=PatientResponse)
async def get_patient(patient_id: UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Patient).where(Patient.id == patient_id, Patient.is_deleted == False)
    )
    patient = result.scalar_one_or_none()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    return patient


@router.put("/{patient_id}", response_model=PatientResponse)
async def update_patient(
    patient_id: UUID, patient: PatientUpdate, db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Patient).where(Patient.id == patient_id, Patient.is_deleted == False)
    )
    db_patient = result.scalar_one_or_none()
    if not db_patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    update_data = patient.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_patient, field, value)

    await db.commit()
    await db.refresh(db_patient)
    return db_patient


@router.post("/{patient_id}/health-wallet")
async def update_health_wallet(
    patient_id: UUID, update: HealthWalletUpdate, db: AsyncSession = Depends(get_db)
):
    wallet = await health_wallet_service.update_health_wallet(
        db, patient_id, update.key, update.value
    )
    return {"status": "success", "wallet": wallet}
