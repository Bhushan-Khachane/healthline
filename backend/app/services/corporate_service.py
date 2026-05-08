from datetime import datetime
from typing import Dict, List, Optional
from uuid import UUID

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import AsyncSessionLocal
from app.models.corporate_account import CorporateAccount
from app.models.corporate_employee import CorporateEmployee
from app.models.patient import Patient
from app.whatsapp.client import create_healthline_main_client

logger = structlog.get_logger()


class CorporateService:
    """
    Corporate wellness module: HR teams purchase HealthLine for Teams.
    """

    async def create_account(
        self,
        db: AsyncSession,
        company_name: str,
        gstin: Optional[str],
        hr_contact_email: str,
        hr_contact_phone: Optional[str],
        employee_count: int,
        subscription_tier: str = "wellness_basic",
    ) -> CorporateAccount:
        account = CorporateAccount(
            company_name=company_name,
            gstin=gstin,
            hr_contact_email=hr_contact_email,
            hr_contact_phone=hr_contact_phone,
            employee_count=employee_count,
            subscription_tier=subscription_tier,
        )
        db.add(account)
        await db.commit()
        await db.refresh(account)
        logger.info("corporate_account_created", corporate_id=str(account.id))
        return account

    async def bulk_enroll_employees(
        self,
        db: AsyncSession,
        corporate_id: UUID,
        employees: List[Dict[str, str]],
    ) -> Dict[str, int]:
        """
        employees: list of {employee_id, phone, email, name}
        """
        enrolled = 0
        invited = 0
        client = create_healthline_main_client()

        for emp in employees:
            phone = emp.get("phone")
            if not phone:
                continue

            # Check if patient already exists
            patient_result = await db.execute(
                select(Patient).where(
                    Patient.phone == phone,
                    Patient.is_deleted == False,
                )
            )
            patient = patient_result.scalar_one_or_none()

            corporate_employee = CorporateEmployee(
                corporate_id=corporate_id,
                patient_id=patient.id if patient else None,
                employee_id=emp.get("employee_id", ""),
                phone=phone,
                email=emp.get("email"),
            )
            db.add(corporate_employee)
            enrolled += 1

            # Send WhatsApp invite
            try:
                name = emp.get("name") or "there"
                await client.send_text(
                    phone,
                    f"Hi {name}, your company has enrolled you in HealthLine Pro — "
                    f"your AI health assistant. Reply START to activate your account.",
                )
                corporate_employee.whatsapp_invite_sent = True
                corporate_employee.whatsapp_invite_sent_at = datetime.utcnow()
                invited += 1
            except Exception as e:
                logger.error("whatsapp_invite_failed", phone=phone, error=str(e))

        await db.commit()
        return {"enrolled": enrolled, "invited": invited}

    async def get_dashboard_metrics(
        self,
        db: AsyncSession,
        corporate_id: UUID,
    ) -> Dict[str, any]:
        """Return anonymised aggregate health metrics for HR dashboard."""
        result = await db.execute(
            select(CorporateEmployee).where(
                CorporateEmployee.corporate_id == corporate_id,
                CorporateEmployee.is_deleted == False,
                CorporateEmployee.consent_given == True,
            )
        )
        employees = result.scalars().all()

        total = len(employees)
        if total == 0:
            return {"total_employees": 0, "metrics": {}}

        # Anonymised metrics (no individual data)
        metrics = {
            "total_enrolled": total,
            "consent_rate": round(
                sum(1 for e in employees if e.consent_given) / total * 100, 1
            ),
            "activation_rate": round(
                sum(1 for e in employees if e.patient_id is not None) / total * 100, 1
            ),
        }
        return metrics

    async def get_account(
        self, db: AsyncSession, corporate_id: UUID
    ) -> Optional[CorporateAccount]:
        result = await db.execute(
            select(CorporateAccount).where(
                CorporateAccount.id == corporate_id,
                CorporateAccount.is_deleted == False,
            )
        )
        return result.scalar_one_or_none()


corporate_service = CorporateService()
