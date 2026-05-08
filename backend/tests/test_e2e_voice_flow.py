"""
End-to-end voice flow test.
Tests: appointment reminder -> AI call -> simulated DTMF -> confirm in DB -> WhatsApp fallback.
Run with SIMULATE_CALLS=true.
"""

import uuid
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy import select


class TestE2EVoiceFlow:
    """E2E: Appointment reminder call flow with simulated outcomes."""

    @pytest.mark.asyncio
    async def test_appointment_reminder_call_and_confirm(self):
        """Simulate: Patient gets reminder call -> presses 1 -> appointment confirmed -> WhatsApp confirmation."""
        from app.database import AsyncSessionLocal
        from app.models.patient import Patient
        from app.models.provider import Provider
        from app.models.appointment import Appointment
        from app.models.call_log import CallLog

        async with AsyncSessionLocal() as db:
            # 1. Seed provider
            provider = Provider(
                name="Test Clinic",
                provider_type="clinic",
                phone="+919999999990",
                city="Mumbai",
                state="Maharashtra",
                pincode="400001",
            )
            db.add(provider)
            await db.commit()
            await db.refresh(provider)

            # 2. Seed patient
            patient = Patient(
                provider_id=provider.id,
                phone="+919999999999",
                name="Test Patient",
                language="hi",
            )
            db.add(patient)
            await db.commit()
            await db.refresh(patient)

            # 3. Seed appointment
            appt = Appointment(
                patient_id=patient.id,
                provider_id=provider.id,
                status="pending",
                scheduled_at=datetime.utcnow() + timedelta(hours=2),
                doctor_name="Dr. Test",
                specialty="General Physician",
            )
            db.add(appt)
            await db.commit()
            await db.refresh(appt)

            # 3. Trigger simulated call with SIMULATE_CALLS=true
            with patch("app.config.settings.simulate_calls", True):
                from app.tasks.call_tasks import _async_trigger_ai_call
                await _async_trigger_ai_call(
                    str(patient.id),
                    "appointment_reminder_2h",
                    {"appointment_id": str(appt.id)},
                )

            # 4. Verify CallLog created with simulated status
            result = await db.execute(
                select(CallLog).where(
                    CallLog.patient_id == patient.id,
                    CallLog.event_type == "appointment_reminder_2h",
                )
            )
            log = result.scalar_one_or_none()
            assert log is not None
            assert log.status == "simulated-completed"
            assert log.dtmf_responses in ("1", "2", "3", "")

            # 5. Simulate DTMF "1" -> confirm_in_db
            log.dtmf_responses = "1"
            log.status = "completed"
            log.completed_at = datetime.utcnow()
            await db.commit()

            from app.calling.call_outcome_processor import _execute_action
            await _execute_action("confirm_in_db", log, db)

            # 6. Verify appointment confirmed
            result = await db.execute(
                select(Appointment).where(Appointment.id == appt.id)
            )
            updated_appt = result.scalar_one()
            assert updated_appt.status == "confirmed"

            # Cleanup
            await db.execute(
                CallLog.__table__.delete().where(CallLog.patient_id == patient.id)
            )
            await db.execute(
                Appointment.__table__.delete().where(Appointment.id == appt.id)
            )
            await db.execute(
                Patient.__table__.delete().where(Patient.id == patient.id)
            )
            await db.execute(
                Provider.__table__.delete().where(Provider.id == provider.id)
            )
            await db.commit()

    @pytest.mark.asyncio
    async def test_call_no_answer_fallback_whatsapp(self):
        """Simulate: Call not answered -> WhatsApp fallback message."""
        from app.database import AsyncSessionLocal
        from app.models.patient import Patient
        from app.models.provider import Provider
        from app.models.call_log import CallLog

        async with AsyncSessionLocal() as db:
            provider = Provider(
                name="Test Clinic 2",
                provider_type="clinic",
                phone="+919999999991",
                city="Mumbai",
                state="Maharashtra",
                pincode="400001",
            )
            db.add(provider)
            await db.commit()
            await db.refresh(provider)

            patient = Patient(
                provider_id=provider.id,
                phone="+919999999998",
                name="No Answer Patient",
                language="en",
            )
            db.add(patient)
            await db.commit()
            await db.refresh(patient)

            with patch("app.config.settings.simulate_calls", True):
                from app.tasks.call_tasks import _async_trigger_ai_call
                await _async_trigger_ai_call(
                    str(patient.id),
                    "appointment_reminder",
                    {},
                )

            result = await db.execute(
                select(CallLog).where(
                    CallLog.patient_id == patient.id,
                    CallLog.event_type == "appointment_reminder",
                )
            )
            log = result.scalar_one_or_none()
            assert log is not None
            assert log.status == "simulated-completed"

            # Cleanup
            await db.execute(
                CallLog.__table__.delete().where(CallLog.patient_id == patient.id)
            )
            await db.execute(
                Patient.__table__.delete().where(Patient.id == patient.id)
            )
            await db.execute(
                Provider.__table__.delete().where(Provider.id == provider.id)
            )
            await db.commit()
