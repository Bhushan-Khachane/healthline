from datetime import datetime, timedelta
from typing import List, Optional
from uuid import UUID

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.consent import Consent

logger = structlog.get_logger()


class ConsentService:
    async def has_consent(
        self, db: AsyncSession, patient_id: UUID, purpose: str
    ) -> bool:
        result = await db.execute(
            select(Consent).where(
                Consent.patient_id == patient_id,
                Consent.purpose == purpose,
                Consent.granted == True,
                Consent.withdrawn_at.is_(None),
                Consent.is_deleted == False,
            )
        )
        consent = result.scalar_one_or_none()
        if not consent:
            return False

        # Check expiration
        if consent.expires_at and consent.expires_at < datetime.utcnow():
            return False

        return True

    async def grant_consent(
        self,
        db: AsyncSession,
        patient_id: UUID,
        purpose: str,
        description: Optional[str] = None,
        expires_at: Optional[datetime] = None,
        consent_method: str = "whatsapp_button",
    ) -> Consent:
        # Check if consent already exists
        result = await db.execute(
            select(Consent).where(
                Consent.patient_id == patient_id,
                Consent.purpose == purpose,
                Consent.is_deleted == False,
            )
        )
        existing = result.scalar_one_or_none()

        if existing:
            existing.granted = True
            existing.granted_at = datetime.utcnow()
            existing.expires_at = expires_at
            existing.withdrawn_at = None
            existing.consent_method = consent_method
            await db.commit()
            await db.refresh(existing)
            logger.info("consent_updated", patient_id=str(patient_id), purpose=purpose)
            return existing

        consent = Consent(
            patient_id=patient_id,
            purpose=purpose,
            description=description or purpose,
            granted=True,
            granted_at=datetime.utcnow(),
            expires_at=expires_at,
            consent_method=consent_method,
        )
        db.add(consent)
        await db.commit()
        await db.refresh(consent)
        logger.info("consent_granted", patient_id=str(patient_id), purpose=purpose)
        return consent

    async def withdraw_consent(
        self,
        db: AsyncSession,
        patient_id: UUID,
        purpose: str,
        reason: Optional[str] = None,
    ) -> Optional[Consent]:
        result = await db.execute(
            select(Consent).where(
                Consent.patient_id == patient_id,
                Consent.purpose == purpose,
                Consent.is_deleted == False,
            )
        )
        consent = result.scalar_one_or_none()
        if not consent:
            return None

        consent.granted = False
        consent.withdrawn_at = datetime.utcnow()
        consent.withdrawn_reason = reason
        await db.commit()
        await db.refresh(consent)
        logger.info("consent_withdrawn", patient_id=str(patient_id), purpose=purpose)
        return consent

    async def get_patient_consents(
        self, db: AsyncSession, patient_id: UUID
    ) -> List[Consent]:
        result = await db.execute(
            select(Consent).where(
                Consent.patient_id == patient_id,
                Consent.is_deleted == False,
            )
        )
        return result.scalars().all()


consent_service = ConsentService()
