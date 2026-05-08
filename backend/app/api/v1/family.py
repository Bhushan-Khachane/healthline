from typing import Any, Dict
from uuid import UUID

import structlog
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.auth import get_current_user
from app.database import get_db
from app.middleware.feature_flags import check_feature_flag
from app.services.family_service import family_service

logger = structlog.get_logger()

router = APIRouter(prefix="/family", tags=["family"])


@router.get("/group")
async def get_family_group(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    _=Depends(check_feature_flag("enable_pro_subscriptions")),
):
    """Get the current patient's family group."""
    patient_id = UUID(current_user["user_id"])
    members = await family_service.get_family_members(db, patient_id)
    if not members:
        return None
    from sqlalchemy import select
    from app.models.family_group import FamilyGroup

    result = await db.execute(
        select(FamilyGroup).where(
            FamilyGroup.admin_patient_id == patient_id,
            FamilyGroup.is_deleted == False,
        )
    )
    group = result.scalar_one_or_none()
    if not group:
        return None
    return {
        "id": str(group.id),
        "admin_patient_id": str(group.admin_patient_id),
        "group_name": group.group_name,
        "created_at": group.created_at.isoformat() if group.created_at else None,
    }


@router.post("/group")
async def create_family_group(
    payload: Dict[str, Any],
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    _=Depends(check_feature_flag("enable_pro_subscriptions")),
):
    """Create a new family group for the current patient."""
    patient_id = UUID(current_user["user_id"])
    group_name = payload.get("group_name", "My Family")
    group = await family_service.create_family_group(db, patient_id, group_name)
    return {
        "id": str(group.id),
        "admin_patient_id": str(group.admin_patient_id),
        "group_name": group.group_name,
        "created_at": group.created_at.isoformat() if group.created_at else None,
    }


@router.get("/members")
async def get_family_members(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    _=Depends(check_feature_flag("enable_pro_subscriptions")),
):
    """Get all family members for the current patient's group."""
    patient_id = UUID(current_user["user_id"])
    members = await family_service.get_family_members(db, patient_id)
    return members


@router.post("/members")
async def add_family_member(
    payload: Dict[str, Any],
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    _=Depends(check_feature_flag("enable_pro_subscriptions")),
):
    """Add a family member by phone number."""
    patient_id = UUID(current_user["user_id"])
    member_phone = payload.get("phone")
    relationship = payload.get("relationship", "family")

    if not member_phone:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="phone is required",
        )

    result = await family_service.add_family_member(
        db, patient_id, member_phone, relationship
    )
    return result
