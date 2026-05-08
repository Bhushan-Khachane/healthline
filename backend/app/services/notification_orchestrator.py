from datetime import datetime
from typing import Any, Dict, List, Optional

import structlog

from app.config import settings
from app.database import AsyncSessionLocal
from app.models.notification_log import NotificationLog
from app.models.patient import Patient
from app.whatsapp.client import create_healthline_main_client

logger = structlog.get_logger()


class NotificationOrchestrator:
    """
    Single entry point for ALL outbound communications.
    Input: event_type + patient_id + context_data
    Output: dispatches to correct channel(s) based on rules matrix.
    """

    CHANNEL_RULES: Dict[str, List[str]] = {
        "appointment_reminder_48h": ["whatsapp", "email"],
        "appointment_reminder_2h": ["whatsapp", "ai_call"],
        "lab_report_ready": ["whatsapp", "ai_call_if_unread_2h"],
        "medicine_refill_5d": ["whatsapp", "ai_call"],
        "ambulance_dispatched": ["whatsapp", "ai_call_family", "sms"],
        "appointment_noshow": ["ai_call", "whatsapp"],
        "payment_due": ["whatsapp", "email"],
        "monthly_health_summary": ["email", "whatsapp"],
        "prescription_ready": ["whatsapp"],
        "order_confirmed": ["whatsapp", "ai_call"],
        "post_consult_followup_3d": ["ai_call", "whatsapp"],
        "health_score_update": ["whatsapp", "email"],
        "clinic_weekly_digest": ["email"],
        "new_patient_onboarding": ["whatsapp"],
    }

    async def dispatch(
        self,
        event_type: str,
        patient_id: str,
        context: dict,
    ) -> None:
        channels = self.CHANNEL_RULES.get(event_type, ["whatsapp"])

        # Gate AI calls behind feature flag
        if not settings.enable_ai_calling:
            channels = [c for c in channels if not c.startswith("ai_call")]
            if not channels:
                channels = ["whatsapp"]

        # Load patient preferences + literacy profile
        async with AsyncSessionLocal() as db:
            from sqlalchemy import select

            result = await db.execute(
                select(Patient).where(
                    Patient.id == patient_id,
                    Patient.is_deleted == False,
                )
            )
            patient = result.scalar_one_or_none()

        if patient:
            # 1. Patient preference override
            wallet = patient.health_wallet_data or {}
            preferred_channel = wallet.get("preferred_channel")
            do_not_call_after_hours = wallet.get("do_not_call_after_hours")

            if preferred_channel:
                # If patient has a strong preference, filter channels accordingly
                if preferred_channel == "text_only":
                    channels = [c for c in channels if c in ("whatsapp", "email", "sms")]
                elif preferred_channel == "voice_only":
                    channels = [c for c in channels if c.startswith("ai_call")]
                elif preferred_channel == "whatsapp":
                    channels = ["whatsapp"]
                elif preferred_channel == "email":
                    channels = ["email"]

            # 2. Literacy heuristic: low literacy → prefer voice over text
            literacy_profile = wallet.get("literacy_profile")
            if literacy_profile == "low" and settings.enable_ai_calling:
                voice_channels = [c for c in channels if c.startswith("ai_call")]
                if voice_channels:
                    channels = voice_channels

            # 3. After-hours guard
            if do_not_call_after_hours:
                from datetime import time

                now = datetime.utcnow().time()
                if now >= time(21, 0) or now <= time(7, 0):
                    channels = [c for c in channels if not c.startswith("ai_call")]

            # 4. DPDP consent check for non-essential channels
            if not patient.consent_granted and event_type not in (
                "ambulance_dispatched",
                "appointment_reminder_2h",
            ):
                channels = ["whatsapp"]  # Fallback to WhatsApp for consent-less patients

        if not channels:
            channels = ["whatsapp"]

        for channel in channels:
            await self._send_to_channel(channel, patient_id, event_type, context)

    async def _send_to_channel(
        self,
        channel: str,
        patient_id: str,
        event_type: str,
        context: dict,
    ) -> None:
        if channel == "whatsapp":
            await self._send_whatsapp(patient_id, event_type, context)
        elif channel == "ai_call":
            await self._trigger_ai_call(patient_id, event_type, context)
        elif channel == "ai_call_if_unread_2h":
            await self._schedule_ai_call_if_unread(patient_id, event_type, context)
        elif channel == "ai_call_family":
            await self._trigger_emergency_calls(patient_id, context)
        elif channel == "email":
            await self._send_email(patient_id, event_type, context)
        elif channel == "sms":
            await self._send_sms(patient_id, event_type, context)

    async def _send_whatsapp(
        self,
        patient_id: str,
        event_type: str,
        context: dict,
    ) -> None:
        async with AsyncSessionLocal() as db:
            from sqlalchemy import select

            result = await db.execute(
                select(Patient).where(
                    Patient.id == patient_id,
                    Patient.is_deleted == False,
                )
            )
            patient = result.scalar_one_or_none()
            if not patient or not patient.phone:
                logger.warning("whatsapp_patient_not_found", patient_id=patient_id)
                return

            client = create_healthline_main_client()
            message = self._build_whatsapp_message(event_type, context)
            try:
                await client.send_text(patient.phone, message)
                await self._log_notification(
                    db, patient_id, event_type, "whatsapp", "sent", message
                )
            except Exception as e:
                logger.error("whatsapp_send_failed", patient_id=patient_id, error=str(e))
                await self._log_notification(
                    db, patient_id, event_type, "whatsapp", "failed", message, str(e)
                )

    async def _trigger_ai_call(
        self,
        patient_id: str,
        event_type: str,
        context: dict,
    ) -> None:
        from app.tasks.call_tasks import trigger_ai_call

        trigger_ai_call.delay(patient_id, event_type, context)
        logger.info("ai_call_queued", patient_id=patient_id, event_type=event_type)

    async def _schedule_ai_call_if_unread(
        self,
        patient_id: str,
        event_type: str,
        context: dict,
    ) -> None:
        from app.tasks.call_tasks import trigger_ai_call

        trigger_ai_call.apply_async(
            args=[patient_id, event_type, context],
            countdown=7200,
        )
        logger.info(
            "ai_call_scheduled_if_unread",
            patient_id=patient_id,
            event_type=event_type,
            countdown=7200,
        )

    async def _trigger_emergency_calls(
        self,
        patient_id: str,
        context: dict,
    ) -> None:
        from app.tasks.call_tasks import trigger_emergency_calls

        trigger_emergency_calls.delay(patient_id, context)
        logger.info("emergency_calls_queued", patient_id=patient_id)

    async def _send_email(
        self,
        patient_id: str,
        event_type: str,
        context: dict,
    ) -> None:
        if not settings.enable_email:
            return

        from app.services.email_service import email_service

        async with AsyncSessionLocal() as db:
            from sqlalchemy import select

            result = await db.execute(
                select(Patient).where(
                    Patient.id == patient_id,
                    Patient.is_deleted == False,
                )
            )
            patient = result.scalar_one_or_none()
            if not patient or not patient.email:
                logger.warning("email_patient_not_found", patient_id=patient_id)
                return

            template_map = {
                "appointment_reminder_48h": "appointment_confirmation",
                "payment_due": "payment_receipt",
                "new_patient_onboarding": "welcome_patient",
                "monthly_health_summary": "welcome_patient",
                "health_score_update": "welcome_patient",
            }
            template_name = template_map.get(event_type, "welcome_patient")

            sent = await email_service.send_template_email(
                to_email=patient.email,
                to_name=patient.name or "Patient",
                template_name=template_name,
                language=patient.language.value if patient.language else "en",
                variables={
                    "name": patient.name or "Patient",
                    **context,
                },
            )
            await self._log_notification(
                db, patient_id, event_type, "email", "sent" if sent else "failed",
                f"template={template_name}",
                None if sent else "email_service_failed",
            )

    async def _send_sms(
        self,
        patient_id: str,
        event_type: str,
        context: dict,
    ) -> None:
        import httpx

        async with AsyncSessionLocal() as db:
            from sqlalchemy import select

            result = await db.execute(
                select(Patient).where(
                    Patient.id == patient_id,
                    Patient.is_deleted == False,
                )
            )
            patient = result.scalar_one_or_none()
            if not patient or not patient.phone:
                return

            message = self._build_whatsapp_message(event_type, context)
            payload = {
                "From": settings.exotel_virtual_number,
                "To": patient.phone,
                "Body": message[:1600],  # Exotel SMS limit
            }

            try:
                auth = (settings.exotel_api_key, settings.exotel_api_token)
                url = f"https://{settings.exotel_subdomain}/v1/Accounts/{settings.exotel_account_sid}/Sms/send"
                async with httpx.AsyncClient(timeout=30.0) as client:
                    resp = await client.post(url, data=payload, auth=auth)
                    resp.raise_for_status()
                await self._log_notification(db, patient_id, event_type, "sms", "sent", message)
                logger.info("sms_sent", patient_id=patient_id, event_type=event_type)
            except Exception as e:
                logger.error("sms_send_failed", patient_id=patient_id, error=str(e))
                await self._log_notification(
                    db, patient_id, event_type, "sms", "failed", message, str(e)
                )

    def _build_whatsapp_message(self, event_type: str, context: dict) -> str:
        builders = {
            "appointment_reminder_48h": lambda c: (
                f"⏰ Reminder: You have an appointment with {c.get('doctor_name')} "
                f"on {c.get('appointment_time', 'soon')}."
            ),
            "appointment_reminder_2h": lambda c: (
                f"⏰ Your appointment with {c.get('doctor_name')} is in 2 hours. "
                f"Please arrive 15 minutes early."
            ),
            "lab_report_ready": lambda c: (
                f"📄 Your {c.get('report_type', 'lab report')} is ready! "
                f"View it here: {c.get('report_link', 'in your HealthLine chat')}."
            ),
            "medicine_refill_5d": lambda c: (
                f"💊 {c.get('medicine_name', 'Your medication')} will run out in 5 days. "
                f"Reply REFILL to place an order."
            ),
            "ambulance_dispatched": lambda c: (
                f"🚑 Ambulance dispatched! ETA: {c.get('eta_minutes', 'calculating')} minutes. "
                f"Driver: {c.get('driver_name')}. Tracking link sent."
            ),
            "payment_due": lambda c: (
                f"💳 Payment of ₹{c.get('amount_due')} for {c.get('service_name')} is pending. "
                f"Reply PAY to receive a payment link."
            ),
            "prescription_ready": lambda c: (
                f"📝 Your prescription is ready. Collect it from {c.get('pharmacy_name', 'the pharmacy')}."
            ),
            "new_patient_onboarding": lambda c: (
                f"🎉 Welcome to HealthLine, {c.get('name', 'there')}! "
                f"Your health journey starts now. Reply HELP anytime."
            ),
        }
        builder = builders.get(event_type)
        if builder:
            return builder(context)
        return f"HealthLine notification: {event_type}."

    async def _log_notification(
        self,
        db,
        patient_id: str,
        event_type: str,
        channel: str,
        status: str,
        content_summary: str = "",
        error_message: Optional[str] = None,
    ) -> None:
        log = NotificationLog(
            patient_id=patient_id,
            event_type=event_type,
            channel=channel,
            status=status,
            content_summary=content_summary[:500],
            sent_at=datetime.utcnow() if status == "sent" else None,
            error_message=error_message,
        )
        db.add(log)
        await db.commit()


notification_orchestrator = NotificationOrchestrator()
