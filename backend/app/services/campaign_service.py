from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

import structlog
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.campaign import Campaign
from app.models.patient import Patient
from app.models.provider import Provider
from app.whatsapp.client import create_healthline_main_client

logger = structlog.get_logger()


class CampaignService:
    """
    Enables providers to run opt-in broadcast campaigns to their patient lists.
    """

    async def create_campaign(
        self,
        db: AsyncSession,
        provider_id: UUID,
        name: str,
        campaign_type: str,
        target_segment: dict,
        message_template: str,
        schedule_at: Optional[datetime] = None,
    ) -> Campaign:
        campaign = Campaign(
            provider_id=provider_id,
            name=name,
            campaign_type=campaign_type,
            target_segment=target_segment,
            message_template=message_template,
            status="scheduled" if schedule_at else "draft",
            scheduled_at=schedule_at,
        )
        db.add(campaign)
        await db.commit()
        await db.refresh(campaign)
        logger.info(
            "campaign_created",
            campaign_id=str(campaign.id),
            provider_id=str(provider_id),
            campaign_type=campaign_type,
        )
        return campaign

    async def get_provider_campaigns(
        self,
        db: AsyncSession,
        provider_id: UUID,
        limit: int = 50,
        offset: int = 0,
    ) -> List[Campaign]:
        result = await db.execute(
            select(Campaign)
            .where(
                Campaign.provider_id == provider_id,
                Campaign.is_deleted == False,
            )
            .order_by(desc(Campaign.created_at))
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all())

    async def send_campaign(
        self,
        db: AsyncSession,
        campaign_id: UUID,
    ) -> Dict[str, Any]:
        result = await db.execute(
            select(Campaign).where(
                Campaign.id == campaign_id,
                Campaign.is_deleted == False,
            )
        )
        campaign = result.scalar_one_or_none()
        if not campaign:
            return {"status": "not_found"}

        if campaign.status in ("sent", "completed"):
            return {"status": "already_sent"}

        # Resolve target patients
        target_patients = await self._resolve_target_patients(db, campaign)
        if not target_patients:
            campaign.status = "failed"
            campaign.completed_at = datetime.utcnow()
            await db.commit()
            return {"status": "no_targets"}

        # Validate message against policy
        validation = self._validate_campaign_message(campaign.message_template)
        if not validation["valid"]:
            campaign.status = "rejected"
            await db.commit()
            return {"status": "rejected", "reason": validation["reason"]}

        client = create_healthline_main_client()
        sent = 0
        failed = 0

        for patient in target_patients:
            if not patient.phone:
                continue
            try:
                await client.send_text(patient.phone, campaign.message_template)
                sent += 1
            except Exception as e:
                logger.error(
                    "campaign_send_failed",
                    patient_id=str(patient.id),
                    campaign_id=str(campaign_id),
                    error=str(e),
                )
                failed += 1

        campaign.status = "completed"
        campaign.sent_count = sent
        campaign.sent_at = datetime.utcnow()
        campaign.completed_at = datetime.utcnow()
        await db.commit()

        logger.info(
            "campaign_completed",
            campaign_id=str(campaign_id),
            sent=sent,
            failed=failed,
        )
        return {"status": "completed", "sent": sent, "failed": failed}

    async def _resolve_target_patients(
        self,
        db: AsyncSession,
        campaign: Campaign,
    ) -> List[Patient]:
        segment = campaign.target_segment or {}
        from sqlalchemy import and_

        conditions = [Patient.provider_id == campaign.provider_id, Patient.is_deleted == False]

        if "condition" in segment:
            conditions.append(
                Patient.chronic_conditions.contains([segment["condition"]])
            )
        if "last_visit_days_ago" in segment:
            from datetime import timedelta

            from app.models.appointment import Appointment

            cutoff = datetime.utcnow() - timedelta(days=segment["last_visit_days_ago"])
            # Subquery: patients who have an appointment within the window
            appt_stmt = (
                select(Appointment.patient_id)
                .where(
                    Appointment.provider_id == campaign.provider_id,
                    Appointment.scheduled_at >= cutoff,
                    Appointment.is_deleted == False,
                )
                .distinct()
            )
            appt_result = await db.execute(appt_stmt)
            recent_patient_ids = {row[0] for row in appt_result.all()}
            conditions.append(Patient.id.in_(recent_patient_ids))

        result = await db.execute(select(Patient).where(and_(*conditions)))
        patients = list(result.scalars().all())

        # Filter opt-in consent
        opted_in = [p for p in patients if p.consent_granted]
        return opted_in

    def _validate_campaign_message(self, message: str) -> dict:
        """Basic health-claim and policy validation."""
        forbidden = [
            "guaranteed cure",
            "100% effective",
            "miracle treatment",
            "no side effects",
        ]
        lower_msg = message.lower()
        for phrase in forbidden:
            if phrase in lower_msg:
                return {"valid": False, "reason": f"Message contains forbidden claim: {phrase}"}
        if len(message) > 4096:
            return {"valid": False, "reason": "Message exceeds 4096 characters"}
        return {"valid": True}

    async def get_campaign_analytics(
        self,
        db: AsyncSession,
        campaign_id: UUID,
    ) -> Dict[str, Any]:
        result = await db.execute(
            select(Campaign).where(
                Campaign.id == campaign_id,
                Campaign.is_deleted == False,
            )
        )
        campaign = result.scalar_one_or_none()
        if not campaign:
            return {"status": "not_found"}

        sent = campaign.sent_count or 0
        delivered = campaign.delivered_count or 0
        read_count = campaign.read_count or 0
        responses = campaign.response_count or 0
        conversions = campaign.conversion_count or 0

        return {
            "campaign_id": str(campaign_id),
            "status": campaign.status,
            "sent": sent,
            "delivered": delivered,
            "read": read_count,
            "responses": responses,
            "conversions": conversions,
            "delivery_rate": round(delivered / sent * 100, 2) if sent else 0,
            "read_rate": round(read_count / sent * 100, 2) if sent else 0,
            "conversion_rate": round(conversions / sent * 100, 2) if sent else 0,
        }


campaign_service = CampaignService()
