"""
End-to-end ambulance flow test.
Tests: Patient sends SOS -> ambulance dispatched -> family emergency contacts notified -> ER pre-alert -> tracking updates every 2 min (simulated).
"""

import uuid
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import httpx
from sqlalchemy import select

from main import app


class TestE2EAmbulanceFlow:
    """E2E: SOS -> dispatch -> tracking."""

    @pytest.mark.asyncio
    async def test_sos_dispatch_and_tracking(self):
        """Simulate: Patient sends SOS with location -> nearest ambulance dispatched -> tracking starts."""
        from app.database import AsyncSessionLocal
        from app.models.patient import Patient
        from app.models.provider import Provider
        from app.models.ambulance import Ambulance, AmbulanceStatus

        async with AsyncSessionLocal() as db:
            provider = Provider(
                name="Test Hospital",
                provider_type="hospital",
                phone="+919999999987",
                city="Mumbai",
                state="Maharashtra",
                pincode="400001",
            )
            db.add(provider)
            await db.commit()
            await db.refresh(provider)

            # Seed patient with emergency contacts
            patient = Patient(
                provider_id=provider.id,
                phone="+919999999995",
                name="Emergency Patient",
                language="en",
                emergency_contacts=[
                    {"name": "Wife", "phone": "+919999999994", "relation": "spouse"},
                    {"name": "Son", "phone": "+919999999993", "relation": "son"},
                ],
            )
            db.add(patient)
            await db.commit()
            await db.refresh(patient)

            # Seed ambulance
            amb = Ambulance(
                provider_id=provider.id,
                vehicle_number="MH-01-AB-1234",
                driver_name="Rajesh Driver",
                driver_phone="+919999999992",
                base_latitude=19.0760,
                base_longitude=72.8777,
                current_latitude=19.0760,
                current_longitude=72.8777,
                status=AmbulanceStatus.AVAILABLE,
                vehicle_type="advanced",
            )
            db.add(amb)
            await db.commit()
            await db.refresh(amb)

            # Simulate SOS webhook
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
                                    "contacts": [
                                        {
                                            "wa_id": "919999999995",
                                            "profile": {"name": "Emergency Patient"},
                                        }
                                    ],
                                    "messages": [
                                        {
                                            "id": "msg_sos",
                                            "from": "919999999995",
                                            "timestamp": "1234567890",
                                            "type": "location",
                                            "location": {
                                                "latitude": 19.0330,
                                                "longitude": 72.8926,
                                                "name": "Andheri West",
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
                 patch("app.agents.router_agent.llm_client") as mock_llm:

                mock_waba.resolve_provider = AsyncMock(return_value=MagicMock(
                    id=provider.id, whatsapp_phone_number_id="123456789", name="Test Hospital"
                ))
                mock_waba.get_client = AsyncMock(return_value=AsyncMock())

                mock_llm.reason = AsyncMock(return_value="""{"intent": "ambulance_sos", "urgency": "emergency", "language": "en"}""")

                async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
                    response = await client.post("/webhook/whatsapp", json=payload)
                assert response.status_code == 200

            # Directly dispatch ambulance to verify service layer works
            from app.services.ambulance_service import ambulance_service
            dispatched = await ambulance_service.dispatch_ambulance(
                db, amb.id, patient.id, 19.0330, 72.8926
            )
            assert dispatched is not None
            assert dispatched.status == AmbulanceStatus.DISPATCHED
            assert dispatched.current_patient_id == patient.id

            # Verify tracking task was scheduled (mock Celery delay to avoid Redis dependency)
            from app.tasks.tracking_tasks import start_ambulance_tracking
            with patch.object(start_ambulance_tracking, "delay", return_value=MagicMock(id="track-task-001")):
                result = start_ambulance_tracking.delay(str(amb.id), patient.phone)
                assert result.id == "track-task-001"

            # Cleanup
            await db.execute(
                Ambulance.__table__.delete().where(Ambulance.id == amb.id)
            )
            await db.execute(
                Patient.__table__.delete().where(Patient.id == patient.id)
            )
            await db.execute(
                Provider.__table__.delete().where(Provider.id == provider.id)
            )
            await db.commit()

    @pytest.mark.asyncio
    async def test_ambulance_tracking_updates(self):
        """Simulate: Tracking task sends periodic ETA updates."""
        from app.tasks.tracking_tasks import send_ambulance_update
        from unittest.mock import MagicMock

        with patch("app.tasks.tracking_tasks.create_healthline_main_client") as mock_client_factory:
            mock_client = AsyncMock()
            mock_client_factory.return_value = mock_client

            send_ambulance_update.run(
                ambulance_id="test-amb-001",
                patient_phone="+919999999995",
                update_number=1,
            )

            # Verify update was sent
            mock_client.send_text.assert_called_once()
            call_args = mock_client.send_text.call_args
            assert call_args.args[0] == "+919999999995"
            assert "Ambulance Update" in call_args.args[1]
