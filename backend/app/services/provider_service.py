from typing import Any, Dict, Optional
from uuid import UUID

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.provider import Provider, ProviderType, SubscriptionTier
from app.schemas.provider import ProviderCreate, ProviderUpdate
from app.utils.encryption import encryption_service

logger = structlog.get_logger()


class ProviderService:
    async def create_provider(
        self, db: AsyncSession, data: ProviderCreate
    ) -> Provider:
        from app.api.v1.auth import get_password_hash

        provider = Provider(
            name=data.name,
            provider_type=data.provider_type,
            legal_name=data.legal_name,
            gstin=data.gstin,
            mci_registration=data.mci_registration,
            phone=data.phone,
            email=data.email,
            website=data.website,
            address_line1=data.address_line1,
            address_line2=data.address_line2,
            city=data.city,
            state=data.state,
            pincode=data.pincode,
            country=data.country,
            latitude=data.latitude,
            longitude=data.longitude,
            whatsapp_number=data.whatsapp_number,
            hms_type=data.hms_type,
            hms_config=data.hms_config,
            subscription_tier=data.subscription_tier,
            is_active=True,
            is_verified=False,
        )
        # Store hashed password in metadata for now (until proper auth table)
        provider.hms_config = {
            **(provider.hms_config or {}),
            "_password_hash": get_password_hash(data.password),
        }
        db.add(provider)
        await db.commit()
        await db.refresh(provider)
        logger.info("provider_created", provider_id=str(provider.id))
        return provider

    async def get_provider(
        self, db: AsyncSession, provider_id: UUID
    ) -> Optional[Provider]:
        result = await db.execute(
            select(Provider).where(Provider.id == provider_id, Provider.is_deleted == False)
        )
        return result.scalar_one_or_none()

    async def get_provider_by_phone(
        self, db: AsyncSession, phone: str
    ) -> Optional[Provider]:
        result = await db.execute(
            select(Provider).where(
                Provider.phone == phone, Provider.is_deleted == False
            )
        )
        return result.scalar_one_or_none()

    async def update_provider(
        self, db: AsyncSession, provider_id: UUID, data: ProviderUpdate
    ) -> Optional[Provider]:
        provider = await self.get_provider(db, provider_id)
        if not provider:
            return None

        update_data = data.model_dump(exclude_unset=True)

        # Encrypt WABA credentials before storing
        if "whatsapp_access_token" in update_data and update_data["whatsapp_access_token"]:
            update_data["whatsapp_access_token"] = encryption_service.encrypt(
                update_data["whatsapp_access_token"]
            )
        if "whatsapp_app_secret" in update_data and update_data["whatsapp_app_secret"]:
            update_data["whatsapp_app_secret"] = encryption_service.encrypt(
                update_data["whatsapp_app_secret"]
            )

        for field, value in update_data.items():
            setattr(provider, field, value)

        await db.commit()
        await db.refresh(provider)
        logger.info("provider_updated", provider_id=str(provider_id))
        return provider

    async def delete_provider(
        self, db: AsyncSession, provider_id: UUID
    ) -> bool:
        provider = await self.get_provider(db, provider_id)
        if not provider:
            return False

        provider.is_deleted = True
        await db.commit()
        logger.info("provider_deleted", provider_id=str(provider_id))
        return True

    async def provision_waba(
        self, db: AsyncSession, provider_id: UUID
    ) -> Dict[str, Any]:
        """Provision a WhatsApp Business Account for a provider.

        In production this calls Meta Business API. In sandbox mode (no real token),
        it generates synthetic WABA credentials so the provider can start testing
        immediately.
        """
        provider = await self.get_provider(db, provider_id)
        if not provider:
            return {"status": "error", "message": "Provider not found"}

        # Validate KYC minimums
        missing = []
        if not provider.name:
            missing.append("name")
        if not provider.phone:
            missing.append("phone")
        if not provider.address_line1:
            missing.append("address")
        if not provider.gstin:
            missing.append("GSTIN")
        if missing:
            return {
                "status": "blocked",
                "message": f"Complete KYC before WABA setup: {', '.join(missing)}",
            }

        # Already provisioned?
        if provider.waba_id and provider.phone_number_id:
            return {
                "status": "active",
                "waba_id": provider.waba_id,
                "phone_number_id": provider.phone_number_id,
                "message": "WABA already provisioned.",
            }

        from app.config import settings

        token = settings.whatsapp_access_token
        is_sandbox = not token or token.startswith("your_")

        if is_sandbox:
            logger.info(
                "waba_sandbox_mode",
                provider_id=str(provider_id),
                note="No real Meta token found. Using synthetic WABA IDs.",
            )
            import uuid as uuid_mod

            synthetic_waba = f"sandbox-waba-{uuid_mod.uuid4().hex[:8]}"
            synthetic_phone_id = f"sandbox-phone-{uuid_mod.uuid4().hex[:8]}"
            provider.waba_id = synthetic_waba
            provider.phone_number_id = synthetic_phone_id
            provider.waba_access_token = encryption_service.encrypt("sandbox_token")
            provider.is_verified = False
            provider.waba_status = "sandbox"
            await db.commit()
            return {
                "status": "sandbox",
                "waba_id": synthetic_waba,
                "phone_number_id": synthetic_phone_id,
                "message": (
                    "Sandbox WABA provisioned. You can test messaging immediately. "
                    "Replace with real Meta credentials for production."
                ),
            }

        # Production path: call Meta Business API
        # NOTE: Meta WABA provisioning requires business verification (2-7 days).
        # For now, we store the token and let the provider complete verification
        # manually in Meta Business Manager, then paste the resulting WABA ID.
        logger.info(
            "waba_production_mode",
            provider_id=str(provider_id),
            note="Meta token present. Storing encrypted token for manual WABA linkage.",
        )
        provider.waba_access_token = encryption_service.encrypt(token)
        provider.waba_status = "pending_verification"
        await db.commit()
        return {
            "status": "pending_verification",
            "message": (
                "Meta token stored. Please create a WABA in Meta Business Manager, "
                "then paste the WABA ID and Phone Number ID in Settings."
            ),
        }


provider_service = ProviderService()
