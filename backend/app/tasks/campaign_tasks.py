from app.services.campaign_service import campaign_service
from app.tasks.async_utils import run_async
from app.tasks.celery_app import celery_app
from app.database import AsyncSessionLocal
import structlog

logger = structlog.get_logger()


@celery_app.task(bind=True, max_retries=2)
def send_campaign(self, campaign_id: str):
    """Send a provider campaign to all targeted patients."""
    try:
        async def _send():
            async with AsyncSessionLocal() as db:
                from uuid import UUID
                result = await campaign_service.send_campaign(db, UUID(campaign_id))
                return result

        result = run_async(_send())
        logger.info("campaign_task_completed", campaign_id=campaign_id, result=result)
        return result
    except Exception as exc:
        logger.error("campaign_task_failed", campaign_id=campaign_id, error=str(exc))
        raise self.retry(exc=exc, countdown=120)
