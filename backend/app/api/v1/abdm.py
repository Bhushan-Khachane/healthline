from datetime import datetime
from typing import Any, Dict
from uuid import UUID

import structlog
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.auth import get_current_user
from app.database import get_db
from app.middleware.feature_flags import check_feature_flag
from app.services.abdm_service import abdm_service

logger = structlog.get_logger()

router = APIRouter(prefix="/abdm", tags=["abdm"])


@router.post("/verify")
async def verify_abha(
    payload: Dict[str, str],
    _=Depends(check_feature_flag("enable_abdm")),
):
    """Verify an existing ABHA ID."""
    abha_number = payload.get("abha_number")
    if not abha_number:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="abha_number is required",
        )
    result = await abdm_service.verify_abha(abha_number)
    return result


@router.post("/create")
async def create_abha(
    payload: Dict[str, str],
    _=Depends(check_feature_flag("enable_abdm")),
):
    """Initiate ABHA creation via Aadhaar OTP."""
    aadhaar = payload.get("aadhaar_number")
    mobile = payload.get("mobile")
    if not aadhaar or not mobile:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="aadhaar_number and mobile are required",
        )
    result = await abdm_service.create_abha(
        patient_id=payload.get("patient_id", ""),
        aadhaar_number=aadhaar,
        mobile=mobile,
    )
    return result


@router.post("/confirm-otp")
async def confirm_abha_otp(
    payload: Dict[str, str],
    _=Depends(check_feature_flag("enable_abdm")),
):
    """Confirm OTP and retrieve ABHA ID."""
    txn_id = payload.get("txn_id")
    otp = payload.get("otp")
    if not txn_id or not otp:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="txn_id and otp are required",
        )
    result = await abdm_service.confirm_abha_otp(txn_id, otp)
    return result


@router.post("/link")
async def link_health_records(
    payload: Dict[str, str],
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    _=Depends(check_feature_flag("enable_abdm")),
):
    """Link HealthLine records to patient's ABHA ID."""
    patient_id = current_user["user_id"]
    abha_id = payload.get("abha_id")
    if not abha_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="abha_id is required",
        )

    result = await abdm_service.link_health_records(patient_id, abha_id)

    # Store link in DB
    from app.database import AsyncSessionLocal
    from sqlalchemy import select
    from app.models.patient import Patient

    async with AsyncSessionLocal() as db2:
        patient_result = await db2.execute(
            select(Patient).where(Patient.id == patient_id)
        )
        patient = patient_result.scalar_one_or_none()
        if patient:
            wallet = patient.health_wallet_data or {}
            wallet["abha_id"] = abha_id
            wallet["abha_linked_at"] = datetime.utcnow().isoformat()
            patient.health_wallet_data = wallet
            await db2.commit()

    return result
