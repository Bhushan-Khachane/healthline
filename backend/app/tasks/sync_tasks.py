import structlog

from app.tasks.async_utils import run_async
from app.tasks.celery_app import celery_app
from app.whatsapp.client import create_healthline_main_client

logger = structlog.get_logger()


@celery_app.task(bind=True, max_retries=3)
def sync_pharmacy_inventory(self, provider_id: str):
    """Sync pharmacy inventory from external systems.

    Phase 1: WhatsApp-based confirmation loop.
    Phase 3: Integrate with GOFRUGAL or other pharmacy POS APIs.
    """
    try:
        logger.info("pharmacy_inventory_sync_started", provider_id=provider_id)

        # In Phase 1, we send a WhatsApp message to the pharmacy
        # asking them to confirm current stock levels.
        # The pharmacy replies with a structured message that updates inventory.
        client = create_healthline_main_client()

        message = (
            "📦 Inventory Sync Request\n\n"
            "Please confirm your current stock levels.\n"
            "Reply with: UPDATE <medicine_name> <quantity>\n\n"
            "Example: UPDATE Paracetamol 500mg 50"
        )

        # In a real implementation, we'd look up the pharmacy's WhatsApp number
        # from the Provider table and send the message.
        # For now, log the intent.
        logger.info(
            "pharmacy_inventory_sync_message_prepared",
            provider_id=provider_id,
            message_preview=message[:60],
        )

        # Future Phase 3 integration:
        # - GOFRUGAL API: fetch real-time stock
        # - Update Medicine.stock_quantity in DB
        # - Alert on low stock
        # - Auto-generate purchase orders

    except Exception as exc:
        logger.error(
            "pharmacy_inventory_sync_failed",
            provider_id=provider_id,
            error=str(exc),
        )
        raise self.retry(exc=exc, countdown=300)
