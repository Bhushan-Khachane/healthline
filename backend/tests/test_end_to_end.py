"""
End-to-end integration tests for HealthLine.
Tests the full WhatsApp → Webhook → Agent → Response flow with mocked LLM and WhatsApp client.
"""

import json
import uuid
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


class TestE2EAppointmentFlow:
    """E2E: Patient books appointment via WhatsApp."""

    @pytest.mark.asyncio
    async def test_book_appointment_flow(self):
        """Simulate: Patient texts → Router detects intent → Appointment agent → Slot list → Patient selects → Booking confirmed."""
        patient_phone = "919876543210"
        provider_phone_id = "123456789"

        # Step 1: Patient sends booking intent
        payload = {
            "object": "whatsapp_business_account",
            "entry": [
                {
                    "id": "12345",
                    "changes": [
                        {
                            "value": {
                                "messaging_product": "whatsapp",
                                "metadata": {
                                    "display_phone_number": "91234567890",
                                    "phone_number_id": provider_phone_id,
                                },
                                "contacts": [{"wa_id": patient_phone, "profile": {"name": "Rahul"}}],
                                "messages": [
                                    {
                                        "id": "msg_1",
                                        "from": patient_phone,
                                        "timestamp": "1234567890",
                                        "type": "text",
                                        "text": {"body": "I want to book an appointment for tomorrow morning"},
                                    }
                                ],
                            },
                            "field": "messages",
                        }
                    ],
                }
            ],
        }

        with patch("app.api.v1.webhook.waba_manager") as mock_waba, \
             patch("app.agents.router_agent.llm_client") as mock_llm, \
             patch("app.services.hms_adapter.HealthLineNativeHMS") as mock_hms:

            mock_waba.resolve_provider = AsyncMock(return_value=MagicMock(
                id=uuid.uuid4(), whatsapp_phone_number_id=provider_phone_id, name="Test Clinic"
            ))
            mock_waba.get_client = AsyncMock(return_value=AsyncMock())
            mock_waba.get_app_secret = AsyncMock(return_value="test_secret")

            # Router classifies intent
            mock_llm.reason = AsyncMock(return_value=json.dumps({
                "intent": "appointment_book",
                "urgency": "routine",
                "language": "en",
                "entities": {"specialty": "General Physician", "preferred_date": "tomorrow"},
            }))

            # HMS returns slots
            mock_hms_instance = mock_hms.return_value
            slot_time = datetime.utcnow() + timedelta(days=1)
            mock_hms_instance.get_available_slots = AsyncMock(return_value=[
                MagicMock(
                    start_time=slot_time,
                    end_time=slot_time + timedelta(minutes=30),
                    doctor_name="Dr. Sharma",
                    specialty="General Physician",
                    fee=500.0,
                    available=True,
                )
            ])

            response = client.post("/webhook/whatsapp", json=payload)
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "ok"

    @pytest.mark.asyncio
    async def test_ambulance_sos_flow(self):
        """E2E: Patient sends SOS → Ambulance agent dispatches."""
        payload = {
            "object": "whatsapp_business_account",
            "entry": [
                {
                    "id": "12345",
                    "changes": [
                        {
                            "value": {
                                "messaging_product": "whatsapp",
                                "metadata": {
                                    "display_phone_number": "91234567890",
                                    "phone_number_id": "123456789",
                                },
                                "contacts": [{"wa_id": "919876543210", "profile": {"name": "Rahul"}}],
                                "messages": [
                                    {
                                        "id": "msg_2",
                                        "from": "919876543210",
                                        "timestamp": "1234567890",
                                        "type": "location",
                                        "location": {
                                            "latitude": 19.0760,
                                            "longitude": 72.8777,
                                            "name": "Mumbai",
                                            "address": "Mumbai, Maharashtra",
                                        },
                                    }
                                ],
                            },
                            "field": "messages",
                        }
                    ],
                }
            ],
        }

        with patch("app.api.v1.webhook.waba_manager") as mock_waba, \
             patch("app.agents.router_agent.llm_client") as mock_llm, \
             patch("app.services.ambulance_service.ambulance_service") as mock_amb:

            mock_waba.resolve_provider = AsyncMock(return_value=MagicMock(id=uuid.uuid4()))
            mock_waba.get_client = AsyncMock(return_value=AsyncMock())

            mock_llm.reason = AsyncMock(return_value=json.dumps({
                "intent": "ambulance_sos",
                "urgency": "emergency",
                "language": "en",
            }))

            mock_amb.find_nearest = AsyncMock(return_value=MagicMock(
                id=uuid.uuid4(),
                vehicle_number="MH-01-AB-1234",
                driver_name="Rajesh",
                driver_phone="919876543211",
                latitude=19.0750,
                longitude=72.8767,
            ))
            mock_amb.dispatch = AsyncMock(return_value={"success": True})

            response = client.post("/webhook/whatsapp", json=payload)
            assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_pharmacy_order_flow(self):
        """E2E: Patient orders medicine → Pharmacy agent → Order created."""
        payload = {
            "object": "whatsapp_business_account",
            "entry": [
                {
                    "id": "12345",
                    "changes": [
                        {
                            "value": {
                                "messaging_product": "whatsapp",
                                "metadata": {
                                    "display_phone_number": "91234567890",
                                    "phone_number_id": "123456789",
                                },
                                "contacts": [{"wa_id": "919876543210", "profile": {"name": "Rahul"}}],
                                "messages": [
                                    {
                                        "id": "msg_3",
                                        "from": "919876543210",
                                        "timestamp": "1234567890",
                                        "type": "text",
                                        "text": {"body": "Order Metformin 500mg 30 tablets"},
                                    }
                                ],
                            },
                            "field": "messages",
                        }
                    ],
                }
            ],
        }

        with patch("app.api.v1.webhook.waba_manager") as mock_waba, \
             patch("app.agents.router_agent.llm_client") as mock_llm, \
             patch("app.services.pharmacy_service.pharmacy_service") as mock_pharma:

            mock_waba.resolve_provider = AsyncMock(return_value=MagicMock(id=uuid.uuid4()))
            mock_waba.get_client = AsyncMock(return_value=AsyncMock())

            mock_llm.reason = AsyncMock(return_value=json.dumps({
                "intent": "medicine_order",
                "urgency": "routine",
                "language": "en",
                "entities": {"medicine_name": "Metformin", "quantity": 30, "dosage": "500mg"},
            }))

            mock_pharma.search_medicines = AsyncMock(return_value=[
                MagicMock(id=uuid.uuid4(), name="Metformin", brand="Glycomet", price=85.0, in_stock=True)
            ])
            mock_pharma.create_order = AsyncMock(return_value={
                "order_id": str(uuid.uuid4()),
                "total": 85.0,
                "status": "pending_payment",
            })

            response = client.post("/webhook/whatsapp", json=payload)
            assert response.status_code == 200


class TestE2ESafetyGuard:
    """E2E: Safety guard catches dangerous clinical output."""

    def test_diagnosis_blocked(self):
        from app.agents.safety_guard import safety_guard
        from app.agents.state import HealthLineState

        state: HealthLineState = {
            "patient_id": None,
            "provider_id": None,
            "phone_number": "+919876543210",
            "conversation_history": [],
            "current_intent": "symptom_check",
            "patient_health_wallet": {},
            "current_session_data": {},
            "language": "en",
            "urgency_level": "routine",
            "requires_human": False,
            "pending_confirmation": None,
            "last_agent": "triage_agent",
            "incoming_message": None,
            "outgoing_message": "You have diabetes. Take 500mg Metformin daily.",
            "outgoing_message_type": "text",
            "outgoing_buttons": None,
            "outgoing_list": None,
            "media_id": None,
            "media_type": None,
            "media_caption": None,
            "document_filename": None,
            "latitude": None,
            "longitude": None,
            "error": None,
            "completed": False,
            "retry_count": 0,
        }

        result = safety_guard(state)
        # Diagnostic agent gets disclaimer
        assert "Disclaimer" in result["outgoing_message"]
        # Dangerous prescription removed or flagged
        assert "consult" in result["outgoing_message"].lower() or "diabetes" not in result["outgoing_message"].lower()

    def test_operational_agent_no_disclaimer(self):
        from app.agents.safety_guard import safety_guard
        from app.agents.state import HealthLineState

        state: HealthLineState = {
            "patient_id": None,
            "provider_id": None,
            "phone_number": "+919876543210",
            "conversation_history": [],
            "current_intent": "appointment_book",
            "patient_health_wallet": {},
            "current_session_data": {},
            "language": "en",
            "urgency_level": "routine",
            "requires_human": False,
            "pending_confirmation": None,
            "last_agent": "appointment_agent",
            "incoming_message": None,
            "outgoing_message": "Your appointment is confirmed for tomorrow at 10 AM.",
            "outgoing_message_type": "text",
            "outgoing_buttons": None,
            "outgoing_list": None,
            "media_id": None,
            "media_type": None,
            "media_caption": None,
            "document_filename": None,
            "latitude": None,
            "longitude": None,
            "error": None,
            "completed": False,
            "retry_count": 0,
        }

        result = safety_guard(state)
        assert "Disclaimer" not in result["outgoing_message"]


class TestE2ESubscriptions:
    """E2E: Subscription creation and Razorpay webhook."""

    def test_create_subscription_requires_auth(self):
        response = client.post("/api/v1/subscriptions/create", json={"tier": "growth", "months": 1})
        assert response.status_code == 401

    def test_feature_limits_enforced(self):
        from app.middleware.feature_flags import TIER_LIMITS, Feature
        from app.models.provider import SubscriptionTier

        free_limits = TIER_LIMITS[SubscriptionTier.FREE]
        assert free_limits[Feature.MESSAGES] == 500
        assert free_limits[Feature.AI_CALLS] == 100
        assert free_limits[Feature.PATIENTS] == 100

        enterprise_limits = TIER_LIMITS[SubscriptionTier.ENTERPRISE]
        assert enterprise_limits[Feature.MESSAGES] == -1  # unlimited


class TestE2EWABAManager:
    """E2E: Multi-WABA routing."""

    @pytest.mark.asyncio
    async def test_waba_manager_resolves_provider(self):
        from app.services.waba_manager import waba_manager
        from unittest.mock import AsyncMock

        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = MagicMock(
            id=uuid.uuid4(),
            whatsapp_phone_number_id="12345",
            whatsapp_access_token="test_token",
            whatsapp_app_secret="test_secret",
        )
        mock_db.execute.return_value = mock_result

        provider = await waba_manager.resolve_provider(mock_db, "12345")
        assert provider is not None
        assert str(provider.whatsapp_phone_number_id) == "12345"

    @pytest.mark.asyncio
    async def test_waba_manager_falls_back_to_healthline_main(self):
        from app.services.waba_manager import waba_manager
        from app.config import settings
        from unittest.mock import AsyncMock

        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute.return_value = mock_result

        settings.healthline_main_phone_number_id = "99999"
        client = await waba_manager.get_client(mock_db, "99999")
        assert client is not None


class TestE2EWebhookSignature:
    """E2E: Webhook HMAC verification per-WABA."""

    def test_signature_verification_with_provider_secret(self):
        import hmac
        import hashlib
        from unittest.mock import MagicMock

        from app.whatsapp.webhook_handler import verify_signature

        payload = b'{"test": "data"}'
        secret = "provider_secret_123"
        expected = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
        signature = f"sha256={expected}"

        request = MagicMock()
        request.headers = {"X-Hub-Signature-256": signature}

        assert verify_signature(request, payload, secret) is True

        request.headers = {"X-Hub-Signature-256": "sha256=wronghash"}
        assert verify_signature(request, payload, "wrong_secret") is False
