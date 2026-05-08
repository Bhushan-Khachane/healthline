#!/usr/bin/env python3
"""Seed script for development data."""

import asyncio
import uuid
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import AsyncSessionLocal, engine
from app.models.ambulance import Ambulance, AmbulanceStatus, AmbulanceType
from app.models.appointment import Appointment, AppointmentStatus, AppointmentType
from app.models.consent import Consent
from app.models.lab_report import LabReport
from app.models.medicine import Medicine, MedicineCategory
from app.models.patient import BloodGroup, Gender, Language, Patient
from app.models.prescription import Prescription
from app.models.provider import Provider, ProviderType, SubscriptionTier
from app.models.conversation import Conversation


async def seed_data():
    async with AsyncSessionLocal() as db:
        # Create test provider (clinic)
        provider = Provider(
            id=uuid.uuid4(),
            name="City Care Clinic",
            provider_type=ProviderType.CLINIC,
            legal_name="City Care Medical Pvt Ltd",
            gstin="27AABCU9603R1ZM",
            phone="+919876543210",
            email="info@citycare.com",
            address_line1="123 Main Road",
            city="Mumbai",
            state="Maharashtra",
            pincode="400001",
            latitude=19.0760,
            longitude=72.8777,
            whatsapp_number="+919876543210",
            subscription_tier=SubscriptionTier.GROWTH,
            is_active=True,
            is_verified=True,
        )
        db.add(provider)

        # Create test patient
        patient = Patient(
            id=uuid.uuid4(),
            provider_id=provider.id,
            phone="+919876543211",
            name="Rahul Sharma",
            email="rahul@example.com",
            gender=Gender.MALE,
            blood_group=BloodGroup.O_POSITIVE,
            language=Language.HI,
            height_cm=170.0,
            weight_kg=75.0,
            allergies=["Penicillin"],
            chronic_conditions=["Type 2 Diabetes", "Hypertension"],
            current_medications=[
                {"name": "Metformin", "dosage": "500mg", "frequency": "twice daily"},
                {"name": "Amlodipine", "dosage": "5mg", "frequency": "once daily"},
            ],
            emergency_contacts=[
                {"name": "Priya Sharma", "phone": "+919876543212", "relation": "wife"}
            ],
            city="Mumbai",
            state="Maharashtra",
            pincode="400001",
            latitude=19.0760,
            longitude=72.8777,
            health_wallet_data={
                "last_bp": "130/85",
                "last_sugar": "140 mg/dL",
                "bmi": 25.9,
            },
            consent_granted=True,
            consent_granted_at=datetime.utcnow(),
        )
        db.add(patient)

        # Create test appointment
        appointment = Appointment(
            id=uuid.uuid4(),
            provider_id=provider.id,
            patient_id=patient.id,
            doctor_name="Dr. Mehta",
            specialty="Cardiology",
            scheduled_at=datetime.utcnow(),
            duration_minutes=30,
            status=AppointmentStatus.CONFIRMED,
            appointment_type=AppointmentType.IN_PERSON,
            fee=500.0,
        )
        db.add(appointment)

        # Create test medicine
        medicine = Medicine(
            id=uuid.uuid4(),
            provider_id=provider.id,
            name="Paracetamol",
            generic_name="Acetaminophen",
            brand_name="Crocin",
            manufacturer="GSK",
            category=MedicineCategory.OTC,
            composition="Paracetamol 500mg",
            form="tablet",
            strength="500mg",
            pack_size="10 tablets",
            mrp=25.0,
            selling_price=22.0,
            stock_quantity=100,
            is_available=True,
        )
        db.add(medicine)

        # Create test ambulance
        ambulance = Ambulance(
            id=uuid.uuid4(),
            provider_id=provider.id,
            vehicle_number="MH01 AB 1234",
            vehicle_type=AmbulanceType.BASIC,
            status=AmbulanceStatus.AVAILABLE,
            driver_name="Ramesh Kumar",
            driver_phone="+919876543213",
            base_latitude=19.0760,
            base_longitude=72.8777,
        )
        db.add(ambulance)

        # Create test consent record
        consent = Consent(
            id=uuid.uuid4(),
            patient_id=patient.id,
            purpose="data_storage",
            description="Store and process health data for appointment booking",
            granted=True,
            granted_at=datetime.utcnow(),
            consent_method="whatsapp_button",
        )
        db.add(consent)

        await db.commit()
        print("✅ Seed data created successfully!")
        print(f"   Provider: {provider.name} ({provider.id})")
        print(f"   Patient: {patient.name} ({patient.id})")
        print(f"   Appointment: {appointment.doctor_name} ({appointment.id})")
        print(f"   Medicine: {medicine.name} ({medicine.id})")
        print(f"   Ambulance: {ambulance.vehicle_number} ({ambulance.id})")


if __name__ == "__main__":
    asyncio.run(seed_data())
