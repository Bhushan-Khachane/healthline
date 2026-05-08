from datetime import datetime
from typing import Dict, List, Optional
from uuid import UUID

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import AsyncSessionLocal
from app.models.family_group import FamilyGroup
from app.models.family_member import FamilyMember
from app.models.patient import Patient
from app.whatsapp.client import create_healthline_main_client

logger = structlog.get_logger()


class FamilyService:
    """
    Pro feature: One patient (admin) manages health records for up to 5 family members.
    """

    MAX_FAMILY_SIZE = 5

    async def create_family_group(
        self, db: AsyncSession, admin_patient_id: UUID, group_name: str
    ) -> FamilyGroup:
        group = FamilyGroup(
            admin_patient_id=admin_patient_id,
            group_name=group_name,
        )
        db.add(group)
        await db.commit()
        await db.refresh(group)
        logger.info("family_group_created", group_id=str(group.id), admin=str(admin_patient_id))
        return group

    async def add_family_member(
        self,
        db: AsyncSession,
        admin_patient_id: UUID,
        member_phone: str,
        relationship: str,
    ) -> Dict[str, str]:
        # Find or create admin group
        group_result = await db.execute(
            select(FamilyGroup).where(
                FamilyGroup.admin_patient_id == admin_patient_id,
                FamilyGroup.is_deleted == False,
            )
        )
        group = group_result.scalar_one_or_none()
        if not group:
            group = await self.create_family_group(db, admin_patient_id, "My Family")

        # Check limit
        count_result = await db.execute(
            select(FamilyMember).where(
                FamilyMember.group_id == group.id,
                FamilyMember.is_deleted == False,
            )
        )
        current_count = len(list(count_result.scalars().all()))
        if current_count >= self.MAX_FAMILY_SIZE:
            return {"status": "error", "message": "Family size limit reached (5 members)."}

        # Check if member already exists as patient
        patient_result = await db.execute(
            select(Patient).where(
                Patient.phone == member_phone,
                Patient.is_deleted == False,
            )
        )
        member_patient = patient_result.scalar_one_or_none()

        if member_patient:
            # Link existing patient
            family_member = FamilyMember(
                group_id=group.id,
                patient_id=member_patient.id,
                relationship=relationship,
                consent_given=False,
            )
            db.add(family_member)
            await db.commit()

            # Send consent request WhatsApp
            await self._send_consent_request(member_patient.phone, member_patient.name or "there")
            return {
                "status": "pending_consent",
                "member_id": str(family_member.id),
                "message": "Consent request sent via WhatsApp.",
            }
        else:
            # Send invite to register on HealthLine first
            client = create_healthline_main_client()
            await client.send_text(
                member_phone,
                "You've been invited to join a family health group on HealthLine. "
                "Reply JOIN to create your account and link your health records.",
            )
            return {
                "status": "invite_sent",
                "message": "WhatsApp invite sent. Member must register first.",
            }

    async def confirm_consent(
        self,
        db: AsyncSession,
        family_member_id: UUID,
    ) -> bool:
        result = await db.execute(
            select(FamilyMember).where(
                FamilyMember.id == family_member_id,
                FamilyMember.is_deleted == False,
            )
        )
        member = result.scalar_one_or_none()
        if not member:
            return False

        member.consent_given = True
        member.consent_given_at = datetime.utcnow()
        await db.commit()
        logger.info("family_consent_confirmed", member_id=str(family_member_id))
        return True

    async def get_family_members(
        self, db: AsyncSession, admin_patient_id: UUID
    ) -> List[Dict]:
        group_result = await db.execute(
            select(FamilyGroup).where(
                FamilyGroup.admin_patient_id == admin_patient_id,
                FamilyGroup.is_deleted == False,
            )
        )
        group = group_result.scalar_one_or_none()
        if not group:
            return []

        result = await db.execute(
            select(FamilyMember, Patient)
            .join(Patient, FamilyMember.patient_id == Patient.id)
            .where(
                FamilyMember.group_id == group.id,
                FamilyMember.is_deleted == False,
            )
        )
        members = []
        for member, patient in result.all():
            members.append({
                "member_id": str(member.id),
                "patient_id": str(patient.id),
                "name": patient.name,
                "phone": patient.phone,
                "relationship": member.relationship,
                "consent_given": member.consent_given,
            })
        return members

    async def _send_consent_request(self, phone: str, name: str) -> None:
        client = create_healthline_main_client()
        await client.send_text(
            phone,
            f"Hi {name}, you've been added to a family health group on HealthLine. "
            f"Reply YES to give consent for shared health record access, or NO to decline.",
        )


family_service = FamilyService()
