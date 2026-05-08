from functools import lru_cache
from typing import Optional

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.provider import Provider
from app.whatsapp.client import WhatsAppClient
from app.utils.encryption import encryption_service

logger = structlog.get_logger()


class WABAManager:
    """Manages multiple WhatsApp Business Account (WABA) clients.

    Each provider clinic/hospital has its own WABA with unique credentials.
    HealthLine also maintains a main WABA for patient discovery and onboarding.
    Provider tokens are encrypted at rest and decrypted at runtime.
    """

    def __init__(self):
        self._healthline_main_client: Optional[WhatsAppClient] = None

    def _get_healthline_main_client(self) -> WhatsAppClient:
        if self._healthline_main_client is None:
            self._healthline_main_client = WhatsAppClient(
                phone_number_id=settings.healthline_main_phone_number_id,
                access_token=settings.healthline_main_waba_access_token,
            )
        return self._healthline_main_client

    async def resolve_provider(
        self, db: AsyncSession, phone_number_id: str
    ) -> Optional[Provider]:
        """Lookup provider by WhatsApp phone_number_id."""
        if not phone_number_id:
            return None
        stmt = select(Provider).where(
            Provider.whatsapp_phone_number_id == phone_number_id,
            Provider.is_active == True,
            Provider.is_deleted == False,
        )
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    def _decrypt_token(self, ciphertext: Optional[str]) -> Optional[str]:
        """Decrypt a Fernet-encrypted token, or return as-is if not encrypted."""
        if not ciphertext:
            return None
        try:
            return encryption_service.decrypt(ciphertext)
        except Exception:
            # If decryption fails, token may be plaintext (legacy) or corrupted
            return ciphertext

    async def get_client(
        self, db: AsyncSession, phone_number_id: str
    ) -> WhatsAppClient:
        """Get the appropriate WhatsAppClient for a given phone_number_id.

        If phone_number_id matches a provider, return provider's client.
        If it matches HealthLine main WABA, return main client.
        Otherwise, fallback to legacy global settings.
        """
        # Check if it's HealthLine main WABA
        if phone_number_id == settings.healthline_main_phone_number_id:
            return self._get_healthline_main_client()

        # Check if it's a provider WABA
        provider = await self.resolve_provider(db, phone_number_id)
        if provider and provider.whatsapp_access_token:
            access_token = self._decrypt_token(provider.whatsapp_access_token)
            return WhatsAppClient(
                phone_number_id=provider.whatsapp_phone_number_id,
                access_token=access_token,
            )

        # Fallback to legacy global settings
        if settings.whatsapp_phone_number_id and settings.whatsapp_access_token:
            logger.warning(
                "waba_fallback_to_legacy",
                phone_number_id=phone_number_id,
            )
            return WhatsAppClient(
                phone_number_id=settings.whatsapp_phone_number_id,
                access_token=settings.whatsapp_access_token,
            )

        # Last resort: HealthLine main client
        logger.warning(
            "waba_unrecognized_phone_number_id",
            phone_number_id=phone_number_id,
        )
        return self._get_healthline_main_client()

    async def get_app_secret(self, db: AsyncSession, phone_number_id: str) -> str:
        """Get the app_secret for webhook signature verification."""
        if phone_number_id == settings.healthline_main_phone_number_id:
            return settings.healthline_main_app_secret

        provider = await self.resolve_provider(db, phone_number_id)
        if provider and provider.whatsapp_app_secret:
            return self._decrypt_token(provider.whatsapp_app_secret) or ""

        # Fallback to legacy global app secret
        return settings.whatsapp_app_secret


# Singleton instance
waba_manager = WABAManager()
