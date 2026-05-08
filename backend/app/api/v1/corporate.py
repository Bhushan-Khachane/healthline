from typing import Any, Dict, List
from uuid import UUID

import structlog
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.auth import get_current_user
from app.database import get_db
from app.middleware.feature_flags import check_feature_flag
from app.services.corporate_service import corporate_service

logger = structlog.get_logger()

router = APIRouter(prefix="/corporate", tags=["corporate"])


@router.post("/accounts")
async def create_corporate_account(
    payload: Dict[str, Any],
    db: AsyncSession = Depends(get_db),
    _=Depends(check_feature_flag("enable_corporate_module")),
):
    """Create a new corporate wellness account."""
    account = await corporate_service.create_account(
        db=db,
        company_name=payload["company_name"],
        gstin=payload.get("gstin"),
        hr_contact_email=payload["hr_contact_email"],
        hr_contact_phone=payload.get("hr_contact_phone"),
        employee_count=payload.get("employee_count", 0),
        subscription_tier=payload.get("subscription_tier", "wellness_basic"),
    )
    return {
        "id": str(account.id),
        "company_name": account.company_name,
        "status": account.status,
    }


@router.post("/{corporate_id}/enroll")
async def bulk_enroll(
    corporate_id: UUID,
    payload: Dict[str, List[Dict[str, str]]],
    db: AsyncSession = Depends(get_db),
    _=Depends(check_feature_flag("enable_corporate_module")),
):
    """Bulk enroll employees via CSV/JSON upload."""
    employees = payload.get("employees", [])
    if not employees:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="employees array is required",
        )

    result = await corporate_service.bulk_enroll_employees(
        db=db,
        corporate_id=corporate_id,
        employees=employees,
    )
    return result


@router.get("/{corporate_id}/dashboard")
async def get_dashboard(
    corporate_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(check_feature_flag("enable_corporate_module")),
):
    """Get anonymised aggregate health metrics for HR dashboard."""
    metrics = await corporate_service.get_dashboard_metrics(db, corporate_id)
    return metrics


@router.get("/{corporate_id}/employees")
async def list_employees(
    corporate_id: UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(check_feature_flag("enable_corporate_module")),
):
    """List enrolled employees (with consent)."""
    from sqlalchemy import select
    from app.models.corporate_employee import CorporateEmployee

    result = await db.execute(
        select(CorporateEmployee).where(
            CorporateEmployee.corporate_id == corporate_id,
            CorporateEmployee.is_deleted == False,
        )
    )
    employees = result.scalars().all()
    return {
        "total": len(employees),
        "employees": [
            {
                "id": str(e.id),
                "employee_id": e.employee_id,
                "phone": e.phone,
                "email": e.email,
                "enrolled_at": e.enrolled_at.isoformat() if e.enrolled_at else None,
                "consent_given": e.consent_given,
            }
            for e in employees
        ],
    }
