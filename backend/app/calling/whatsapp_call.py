from typing import Any, Dict

import structlog

from app.calling.call_engine import HealthLineCallEngine
from app.config import settings

logger = structlog.get_logger()


class WhatsAppCallHandler:
    """
    Handle WhatsApp Business Calling API events.
    Uses Pipecat pipeline directly without Exotel PSTN.
    """

    async def handle_incoming_call(
        self,
        patient_id: str,
        event_type: str,
        context: Dict[str, Any],
    ) -> None:
        """Handle a WhatsApp Business Calling API event.

        Meta WhatsApp Calling API is in limited BSP beta.
        Until then, we send a WhatsApp text fallback inviting the patient
to reply in the chat or call back.
        """
        logger.info(
            "whatsapp_call_received",
            patient_id=patient_id,
            event_type=event_type,
        )

        from app.whatsapp.client import create_healthline_main_client

        client = create_healthline_main_client()
        try:
            await client.send_text(
                context.get("patient_phone", ""),
                (
                    "We tried calling you via WhatsApp but couldn't connect. "
                    "Please reply here or tap to call us back. "
                    "For emergencies, dial 108."
                ),
            )
            logger.info("whatsapp_call_fallback_sent", patient_id=patient_id)
        except Exception as e:
            logger.error("whatsapp_call_fallback_failed", patient_id=patient_id, error=str(e))
