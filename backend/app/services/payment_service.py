from datetime import datetime, timedelta
from typing import Any, Dict, Optional
from uuid import UUID

import httpx
import structlog

from app.config import settings
from app.database import AsyncSessionLocal
from app.models.order import MedicineOrder, OrderStatus
from app.tasks.reminder_tasks import send_medication_reminder
from app.whatsapp.client import create_healthline_main_client

logger = structlog.get_logger()


class PaymentService:
    async def create_payment_link(
        self,
        amount: float,
        description: str,
        patient_phone: str,
        patient_name: str,
        internal_order_id: Optional[str] = None,
    ) -> Optional[str]:
        if not settings.razorpay_key_id or not settings.razorpay_key_secret:
            logger.warning("razorpay_not_configured")
            return None

        payload = {
            "amount": int(amount * 100),  # paise
            "currency": "INR",
            "description": description,
            "customer": {
                "name": patient_name,
                "contact": patient_phone,
            },
            "notify": {"sms": True, "whatsapp": True},
            "reminder_enable": True,
            "notes": {"source": "healthline", "patient_phone": patient_phone},
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                resp = await client.post(
                    "https://api.razorpay.com/v1/payment_links",
                    json=payload,
                    auth=(settings.razorpay_key_id, settings.razorpay_key_secret),
                )
                resp.raise_for_status()
                data = resp.json()
                short_url = data.get("short_url")
                payment_link_id = data.get("id")

                # Store payment_link_id against internal order if provided
                if internal_order_id and payment_link_id:
                    try:
                        async with AsyncSessionLocal() as db:
                            stmt = select(MedicineOrder).where(
                                MedicineOrder.id == UUID(internal_order_id),
                                MedicineOrder.is_deleted == False,
                            )
                            result = await db.execute(stmt)
                            order = result.scalar_one_or_none()
                            if order:
                                order.payment_link_id = payment_link_id
                                await db.commit()
                    except Exception as e:
                        logger.error("store_payment_link_id_failed", error=str(e))

                return short_url
            except Exception as e:
                logger.error("payment_link_creation_failed", error=str(e))
                return None

    def verify_webhook_signature(self, payload: bytes, signature: str) -> bool:
        import hmac
        import hashlib

        expected = hmac.new(
            settings.razorpay_webhook_secret.encode(),
            payload,
            hashlib.sha256,
        ).hexdigest()
        return hmac.compare_digest(expected, signature)

    async def handle_payment_success(self, order_id: str) -> Dict[str, Any]:
        """Handle successful payment - lookup order, update status, send confirmation, schedule reminders."""
        logger.info("payment_success", order_id=order_id)
        try:
            async with AsyncSessionLocal() as db:
                from sqlalchemy import select
                from app.models.patient import Patient

                # 1. Lookup order by Razorpay order ID or payment link ID
                stmt = select(MedicineOrder).where(
                    MedicineOrder.razorpay_order_id == order_id,
                    MedicineOrder.is_deleted == False,
                )
                result = await db.execute(stmt)
                order = result.scalar_one_or_none()

                if not order:
                    stmt = select(MedicineOrder).where(
                        MedicineOrder.payment_link_id == order_id,
                        MedicineOrder.is_deleted == False,
                    )
                    result = await db.execute(stmt)
                    order = result.scalar_one_or_none()

                if not order:
                    logger.warning("order_not_found", order_id=order_id)
                    return {"status": "not_found", "order_id": order_id}

                # 2. Update order status
                order.status = OrderStatus.CONFIRMED
                order.payment_status = "paid"
                order.updated_at = datetime.utcnow()
                await db.commit()
                await db.refresh(order)

                # 3. Fetch patient for WhatsApp confirmation
                patient_result = await db.execute(
                    select(Patient).where(Patient.id == order.patient_id)
                )
                patient = patient_result.scalar_one_or_none()

                if patient and patient.phone:
                    try:
                        client = create_healthline_main_client()
                        total = order.total_amount or 0.0
                        item_count = len(order.items) if order.items else 0
                        message = (
                            f"✅ Payment Confirmed!\n\n"
                            f"Order Amount: ₹{total:.2f}\n"
                            f"Items: {item_count}\n\n"
                            f"Your order is confirmed and will be processed shortly. "
                            f"You'll receive tracking updates once it ships."
                        )
                        await client.send_text(patient.phone, message)
                        logger.info("payment_confirmation_whatsapp_sent", order_id=order_id)
                    except Exception as e:
                        logger.error("payment_confirmation_whatsapp_failed", order_id=order_id, error=str(e))

                # 4. Schedule medication/delivery reminders
                try:
                    from app.tasks.reminder_tasks import send_medication_reminder
                    from app.tasks.celery_app import celery_app

                    items = order.items or []
                    for idx, item in enumerate(items):
                        medicine_name = item.get("medicine_name") or item.get("medicine_id", "Medicine")
                        # Schedule a reminder 24 hours after payment as a follow-up
                        send_medication_reminder.apply_async(
                            args=[patient.phone, medicine_name, "As prescribed"],
                            countdown=86400 + (idx * 300),
                        )
                    logger.info("payment_reminders_scheduled", order_id=order_id, reminders=len(items))
                except Exception as e:
                    logger.error("schedule_reminders_failed", order_id=order_id, error=str(e))

                return {"status": "success", "order_id": order_id, "medicine_order_id": str(order.id)}
        except Exception as e:
            logger.error("handle_payment_success_failed", order_id=order_id, error=str(e))
            return {"status": "error", "order_id": order_id, "error": str(e)}

    # ------------------------------------------------------------------
    # Subscription helpers
    # ------------------------------------------------------------------

    def _get_tier_amount(self, tier) -> Optional[int]:
        """Return Razorpay plan amount in paise for a given tier."""
        mapping = {
            "free": 0,
            "growth": 49900,
            "scale": 199900,
            "enterprise": 999900,
        }
        return mapping.get(tier.value)

    def get_feature_limits(self, tier) -> Dict[str, Any]:
        """Return feature limits dictionary for a subscription tier."""
        from app.models.provider import SubscriptionTier

        limits = {
            SubscriptionTier.FREE: {
                "messages_per_month": 500,
                "ai_calls_per_month": 100,
                "storage_gb": 1,
                "max_patients": 100,
            },
            SubscriptionTier.GROWTH: {
                "messages_per_month": 5000,
                "ai_calls_per_month": 1000,
                "storage_gb": 10,
                "max_patients": 500,
            },
            SubscriptionTier.SCALE: {
                "messages_per_month": 25000,
                "ai_calls_per_month": 5000,
                "storage_gb": 50,
                "max_patients": 2000,
            },
            SubscriptionTier.ENTERPRISE: {
                "messages_per_month": -1,
                "ai_calls_per_month": -1,
                "storage_gb": -1,
                "max_patients": -1,
            },
        }
        return limits.get(tier, limits[SubscriptionTier.FREE])

    async def create_razorpay_subscription(
        self,
        provider_id: str,
        tier,
        months: int = 1,
    ) -> Optional[Dict[str, Any]]:
        """Create a Razorpay plan + subscription and return the subscription object."""
        if not settings.razorpay_key_id or not settings.razorpay_key_secret:
            logger.warning("razorpay_not_configured")
            return None

        plan_amount = self._get_tier_amount(tier)
        if plan_amount is None or plan_amount == 0:
            logger.warning("invalid_tier_or_free_tier", tier=tier.value)
            return None

        import time

        # 1. Create plan
        plan_payload = {
            "item": {
                "name": f"HealthLine {tier.value.title()}",
                "amount": plan_amount,
                "currency": "INR",
                "description": f"{tier.value.title()} tier subscription",
            },
            "period": "monthly",
            "interval": 1,
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                plan_resp = await client.post(
                    "https://api.razorpay.com/v1/plans",
                    json=plan_payload,
                    auth=(settings.razorpay_key_id, settings.razorpay_key_secret),
                )
                plan_resp.raise_for_status()
                plan_data = plan_resp.json()
                plan_id = plan_data.get("id")
            except Exception as e:
                logger.error("razorpay_plan_creation_failed", error=str(e))
                return None

            # 2. Create subscription
            start_at = int(time.time()) + 300  # start 5 mins from now
            subscription_payload = {
                "plan_id": plan_id,
                "total_count": months,
                "quantity": 1,
                "customer_notify": 1,
                "start_at": start_at,
                "notes": {
                    "source": "healthline",
                    "provider_id": provider_id,
                    "tier": tier.value,
                },
            }

            try:
                sub_resp = await client.post(
                    "https://api.razorpay.com/v1/subscriptions",
                    json=subscription_payload,
                    auth=(settings.razorpay_key_id, settings.razorpay_key_secret),
                )
                sub_resp.raise_for_status()
                sub_data = sub_resp.json()
                sub_data["plan_id"] = plan_id
                return sub_data
            except Exception as e:
                logger.error("razorpay_subscription_creation_failed", error=str(e))
                return None

    async def handle_subscription_webhook(
        self,
        db,
        event: str,
        entity: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Process Razorpay subscription webhook events."""
        from sqlalchemy import select

        from app.models.provider import Provider, SubscriptionTier
        from app.models.subscription import Subscription, SubscriptionStatus

        razorpay_sub_id = entity.get("id")
        razorpay_status = entity.get("status")
        notes = entity.get("notes") or {}
        provider_id = notes.get("provider_id")

        logger.info(
            "subscription_webhook_received",
            event=event,
            razorpay_subscription_id=razorpay_sub_id,
            status=razorpay_status,
            provider_id=provider_id,
        )

        status_mapping = {
            "created": SubscriptionStatus.PENDING,
            "authenticated": SubscriptionStatus.PENDING,
            "active": SubscriptionStatus.ACTIVE,
            "pending": SubscriptionStatus.PENDING,
            "halted": SubscriptionStatus.HALTED,
            "cancelled": SubscriptionStatus.CANCELLED,
            "completed": SubscriptionStatus.EXPIRED,
            "expired": SubscriptionStatus.EXPIRED,
        }
        new_status = status_mapping.get(razorpay_status, SubscriptionStatus.PENDING)

        result = await db.execute(
            select(Subscription).where(
                Subscription.razorpay_subscription_id == razorpay_sub_id
            )
        )
        subscription = result.scalar_one_or_none()

        if subscription:
            subscription.status = new_status

            if event in ("subscription.activated", "subscription.charged"):
                subscription.start_date = datetime.utcnow()
                subscription.end_date = datetime.utcnow() + timedelta(days=30)
            elif event == "subscription.cancelled":
                subscription.end_date = datetime.utcnow()

            # Sync provider tier & expiry
            provider_result = await db.execute(
                select(Provider).where(Provider.id == subscription.provider_id)
            )
            provider = provider_result.scalar_one_or_none()
            if provider:
                provider.subscription_tier = subscription.tier
                if new_status == SubscriptionStatus.ACTIVE:
                    provider.subscription_expires_at = subscription.end_date
                elif new_status in (
                    SubscriptionStatus.CANCELLED,
                    SubscriptionStatus.EXPIRED,
                ):
                    provider.subscription_tier = SubscriptionTier.FREE
                    provider.subscription_expires_at = None

            await db.commit()
            logger.info(
                "subscription_updated",
                subscription_id=str(subscription.id),
                new_status=new_status.value,
            )

        return {
            "status": "processed",
            "event": event,
            "razorpay_subscription_id": razorpay_sub_id,
        }


    # ------------------------------------------------------------------
    # HealthLine Pro subscriptions
    # ------------------------------------------------------------------

    PRO_PLANS = {
        "individual_monthly": {"amount": 24900, "period": "monthly", "interval": 1},
        "individual_annual": {"amount": 229900, "period": "monthly", "interval": 12},
        "family_monthly": {"amount": 59900, "period": "monthly", "interval": 1},
        "family_annual": {"amount": 549900, "period": "monthly", "interval": 12},
    }

    async def create_patient_subscription(
        self,
        patient_id: str,
        plan_type: str,
    ) -> Optional[Dict[str, Any]]:
        """Create a Razorpay plan + subscription for a HealthLine Pro patient."""
        if not settings.razorpay_key_id or not settings.razorpay_key_secret:
            logger.warning("razorpay_not_configured")
            return None

        plan = self.PRO_PLANS.get(plan_type)
        if not plan:
            logger.warning("invalid_pro_plan", plan_type=plan_type)
            return None

        import time

        # 1. Create plan
        plan_payload = {
            "item": {
                "name": f"HealthLine Pro {plan_type}",
                "amount": plan["amount"],
                "currency": "INR",
                "description": f"HealthLine Pro {plan_type}",
            },
            "period": plan["period"],
            "interval": plan["interval"],
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                plan_resp = await client.post(
                    "https://api.razorpay.com/v1/plans",
                    json=plan_payload,
                    auth=(settings.razorpay_key_id, settings.razorpay_key_secret),
                )
                plan_resp.raise_for_status()
                plan_data = plan_resp.json()
                razorpay_plan_id = plan_data.get("id")
            except Exception as e:
                logger.error("pro_plan_creation_failed", error=str(e))
                return None

            # 2. Create subscription
            start_at = int(time.time()) + 300
            subscription_payload = {
                "plan_id": razorpay_plan_id,
                "total_count": plan["interval"],
                "quantity": 1,
                "customer_notify": 1,
                "start_at": start_at,
                "notes": {
                    "source": "healthline",
                    "patient_id": patient_id,
                    "plan_type": plan_type,
                    "entity_type": "patient",
                },
            }

            try:
                sub_resp = await client.post(
                    "https://api.razorpay.com/v1/subscriptions",
                    json=subscription_payload,
                    auth=(settings.razorpay_key_id, settings.razorpay_key_secret),
                )
                sub_resp.raise_for_status()
                sub_data = sub_resp.json()
                sub_data["plan_id"] = razorpay_plan_id
                return sub_data
            except Exception as e:
                logger.error("pro_subscription_creation_failed", error=str(e))
                return None

    async def send_payment_link_via_whatsapp(
        self,
        patient_phone: str,
        amount: int,
        purpose: str,
    ) -> Optional[str]:
        """Generate Razorpay payment link and send via WhatsApp interactive button."""
        short_url = await self.create_payment_link(
            amount=amount / 100,
            description=purpose,
            patient_phone=patient_phone,
            patient_name="Patient",
        )
        if not short_url:
            return None

        from app.whatsapp.client import create_healthline_main_client

        client = create_healthline_main_client()
        try:
            await client.send_text(
                patient_phone,
                f"💳 Payment of ₹{amount / 100:.0f} for {purpose}\n\n{short_url}",
            )
            logger.info(
                "payment_link_whatsapp_sent",
                phone=patient_phone,
                amount=amount,
            )
            return short_url
        except Exception as e:
            logger.error("payment_link_whatsapp_failed", error=str(e))
            return None

    # ------------------------------------------------------------------
    # Commission tracking
    # ------------------------------------------------------------------

    async def record_transaction(
        self,
        db,
        transaction_type: str,
        provider_id: str,
        patient_id: str,
        gross_amount: int,
        commission_rate: float,
        razorpay_order_id: str,
    ) -> Dict[str, Any]:
        """Record a commissionable transaction."""
        from app.models.transaction import Transaction

        commission_amount = int(gross_amount * commission_rate)
        txn = Transaction(
            transaction_type=transaction_type,
            provider_id=provider_id,
            patient_id=patient_id,
            gross_amount=gross_amount,
            commission_rate=commission_rate,
            commission_amount=commission_amount,
            razorpay_order_id=razorpay_order_id,
            status="pending",
        )
        db.add(txn)
        await db.commit()
        logger.info(
            "transaction_recorded",
            transaction_id=str(txn.id),
            provider_id=provider_id,
            commission=commission_amount,
        )
        return {
            "transaction_id": str(txn.id),
            "commission_amount": commission_amount,
            "status": "pending",
        }


payment_service = PaymentService()
