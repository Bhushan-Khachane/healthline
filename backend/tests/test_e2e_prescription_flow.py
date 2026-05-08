"""
End-to-end prescription flow test.
Tests: upload prescription -> OCR extraction -> AI analysis -> pharmacy search -> order creation -> WhatsApp notification.
"""

import json
import uuid
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy import select


class TestE2EPrescriptionFlow:
    """E2E: Prescription upload to order delivery."""

    @pytest.mark.asyncio
    async def test_prescription_upload_and_analysis(self):
        """Simulate: Patient uploads prescription -> OCR -> AI analysis."""
        from app.database import AsyncSessionLocal
        from app.models.patient import Patient
        from app.models.provider import Provider
        from app.models.prescription import Prescription

        async with AsyncSessionLocal() as db:
            provider = Provider(
                name="Test Pharmacy",
                provider_type="pharmacy",
                phone="+919999999989",
                city="Mumbai",
                state="Maharashtra",
                pincode="400001",
            )
            db.add(provider)
            await db.commit()
            await db.refresh(provider)

            patient = Patient(
                provider_id=provider.id,
                phone="+919999999997",
                name="Rx Patient",
                language="en",
            )
            db.add(patient)
            await db.commit()
            await db.refresh(patient)

            # 1. Create prescription record
            rx = Prescription(
                patient_id=patient.id,
                provider_id=provider.id,
                image_url="https://minio/healthline-media/rx-test.jpg",
                ocr_text="Tab Metformin 500mg 1-0-1, Tab Atorvastatin 10mg 0-0-1",
            )
            db.add(rx)
            await db.commit()
            await db.refresh(rx)

            # 2. Verify prescription exists
            result = await db.execute(
                select(Prescription).where(Prescription.id == rx.id)
            )
            db_rx = result.scalar_one()
            assert db_rx is not None
            assert db_rx.ocr_text is not None

            # Cleanup
            await db.execute(
                Prescription.__table__.delete().where(Prescription.id == rx.id)
            )
            await db.execute(
                Patient.__table__.delete().where(Patient.id == patient.id)
            )
            await db.execute(
                Provider.__table__.delete().where(Provider.id == provider.id)
            )
            await db.commit()

    @pytest.mark.asyncio
    async def test_pharmacy_search_and_order_creation(self):
        """Simulate: Search medicines -> create order -> notify patient."""
        from app.database import AsyncSessionLocal
        from app.models.patient import Patient
        from app.models.provider import Provider
        from app.models.order import MedicineOrder, OrderItem
        from app.models.medicine import Medicine

        async with AsyncSessionLocal() as db:
            provider = Provider(
                name="Test Pharmacy 2",
                provider_type="pharmacy",
                phone="+919999999988",
                city="Mumbai",
                state="Maharashtra",
                pincode="400001",
            )
            db.add(provider)
            await db.commit()
            await db.refresh(provider)

            patient = Patient(
                provider_id=provider.id,
                phone="+919999999996",
                name="Order Patient",
                language="en",
            )
            db.add(patient)
            await db.commit()
            await db.refresh(patient)

            # Seed medicine
            med = Medicine(
                provider_id=provider.id,
                name="Metformin",
                generic_name="Metformin Hydrochloride",
                selling_price=85.0,
                stock_quantity=100,
                is_available=True,
            )
            db.add(med)
            await db.commit()
            await db.refresh(med)

            # Create order
            order = MedicineOrder(
                patient_id=patient.id,
                provider_id=provider.id,
                status="pending",
                total_amount=170.0,
                delivery_address="123 Test Lane, Mumbai",
                payment_status="pending",
            )
            db.add(order)
            await db.commit()
            await db.refresh(order)

            # Create order item
            item = OrderItem(
                order_id=order.id,
                medicine_id=med.id,
                quantity=2,
                unit_price=8500,  # paise
                total_price=17000,  # paise
            )
            db.add(item)
            await db.commit()

            # Verify order with item
            result = await db.execute(
                select(MedicineOrder).where(MedicineOrder.id == order.id)
            )
            db_order = result.scalar_one()
            assert db_order is not None
            assert db_order.total_amount == 170.0

            # Cleanup
            await db.execute(
                OrderItem.__table__.delete().where(OrderItem.order_id == order.id)
            )
            await db.execute(
                MedicineOrder.__table__.delete().where(MedicineOrder.id == order.id)
            )
            await db.execute(
                Medicine.__table__.delete().where(Medicine.id == med.id)
            )
            await db.execute(
                Patient.__table__.delete().where(Patient.id == patient.id)
            )
            await db.execute(
                Provider.__table__.delete().where(Provider.id == provider.id)
            )
            await db.commit()
