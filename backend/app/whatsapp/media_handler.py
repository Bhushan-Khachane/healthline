import io
from typing import Optional

import structlog
from minio import Minio

from app.config import settings

logger = structlog.get_logger()


class MediaHandler:
    def __init__(self):
        self.minio_client = Minio(
            settings.minio_endpoint,
            access_key=settings.minio_access_key,
            secret_key=settings.minio_secret_key,
            secure=settings.minio_secure,
        )
        self._bucket_ready = False

    def _ensure_bucket(self):
        if self._bucket_ready:
            return True
        try:
            if not self.minio_client.bucket_exists(settings.minio_bucket_name):
                self.minio_client.make_bucket(settings.minio_bucket_name)
                logger.info("minio_bucket_created", bucket=settings.minio_bucket_name)
            self._bucket_ready = True
            return True
        except Exception as e:
            logger.error("minio_bucket_error", error=str(e))
            return False

    async def download_and_store(
        self, media_id: str, patient_id: str, file_prefix: str = "media", wa_client=None
    ) -> Optional[str]:
        if not self._ensure_bucket():
            return None
        try:
            if wa_client is None:
                raise ValueError("wa_client is required for media download")
            data = await wa_client.download_media(media_id)
            file_name = f"{file_prefix}/{patient_id}/{media_id}.bin"

            self.minio_client.put_object(
                settings.minio_bucket_name,
                file_name,
                io.BytesIO(data),
                length=len(data),
                content_type="application/octet-stream",
            )

            logger.info(
                "media_stored",
                media_id=media_id,
                patient_id=patient_id,
                path=file_name,
                size=len(data),
            )
            return file_name

        except Exception as e:
            logger.error("media_store_failed", media_id=media_id, error=str(e))
            return None

    def get_presigned_url(self, object_name: str, expiry: int = 3600) -> Optional[str]:
        if not self._ensure_bucket():
            return None
        try:
            return self.minio_client.presigned_get_object(
                settings.minio_bucket_name,
                object_name,
                expires=expiry,
            )
        except Exception as e:
            logger.error("presigned_url_error", object_name=object_name, error=str(e))
            return None


media_handler = MediaHandler()
