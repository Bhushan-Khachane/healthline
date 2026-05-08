"""HMS (Hospital Management System) Adapter Interface.

HealthLine Native HMS is the default. External HMS integrations (Practo Ray,
Medanta, etc.) can be plugged in by implementing this interface.
"""

from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from uuid import UUID

import structlog

from app.schemas.appointment import SlotResponse

logger = structlog.get_logger()


class HMSAdapter(ABC):
    """Abstract interface for Hospital Management System integrations."""

    @abstractmethod
    async def get_available_slots(
        self,
        provider_id: UUID,
        specialty: Optional[str] = None,
        date: Optional[datetime] = None,
        doctor_name: Optional[str] = None,
    ) -> List[SlotResponse]:
        """Return available appointment slots."""
        pass

    @abstractmethod
    async def book_appointment(
        self,
        provider_id: UUID,
        patient_id: UUID,
        slot_start: datetime,
        specialty: Optional[str] = None,
        doctor_name: Optional[str] = None,
        appointment_type: str = "in_person",
        notes: Optional[str] = None,
    ) -> Dict:
        """Book an appointment and return booking details."""
        pass

    @abstractmethod
    async def cancel_appointment(
        self, provider_id: UUID, appointment_id: str
    ) -> bool:
        """Cancel an existing appointment."""
        pass

    @abstractmethod
    async def get_appointment_status(
        self, provider_id: UUID, appointment_id: str
    ) -> Optional[Dict]:
        """Get current status of an appointment."""
        pass

    @abstractmethod
    async def check_in_patient(
        self, provider_id: UUID, appointment_id: str
    ) -> bool:
        """Mark patient as checked in."""
        pass


class HealthLineNativeHMS(HMSAdapter):
    """Default HMS adapter using HealthLine's own scheduling system."""

    def __init__(self):
        self._slots_cache: Dict[str, List[SlotResponse]] = {}

    async def get_available_slots(
        self,
        provider_id: UUID,
        specialty: Optional[str] = None,
        date: Optional[datetime] = None,
        doctor_name: Optional[str] = None,
    ) -> List[SlotResponse]:
        """Generate mock slots for the requested date."""
        from app.database import AsyncSessionLocal
        from app.models.appointment import Appointment
        from sqlalchemy import select, and_

        base_date = date or datetime.utcnow().replace(
            hour=0, minute=0, second=0, microsecond=0
        )

        # Standard clinic hours: 9 AM - 5 PM, 30-min slots
        slots = []
        for hour in range(9, 17):
            for minute in [0, 30]:
                start = base_date.replace(hour=hour, minute=minute)
                if start < datetime.utcnow():
                    continue
                end = start + timedelta(minutes=30)
                slots.append(
                    SlotResponse(
                        start_time=start,
                        end_time=end,
                        doctor_name=doctor_name or f"Dr. {specialty or 'General'} Expert",
                        specialty=specialty or "General Physician",
                        fee=500.0,
                        available=True,
                    )
                )

        # Mark booked slots as unavailable
        async with AsyncSessionLocal() as db:
            day_start = base_date
            day_end = day_start + timedelta(days=1)
            stmt = select(Appointment).where(
                and_(
                    Appointment.provider_id == provider_id,
                    Appointment.scheduled_at >= day_start,
                    Appointment.scheduled_at < day_end,
                    Appointment.status.in_(["pending", "confirmed", "checked_in", "in_progress"]),
                    Appointment.is_deleted == False,
                )
            )
            result = await db.execute(stmt)
            booked = result.scalars().all()

            for appt in booked:
                for slot in slots:
                    if slot.start_time == appt.scheduled_at:
                        slot.available = False

        logger.info(
            "native_hms_slots_generated",
            provider_id=str(provider_id),
            date=base_date.isoformat(),
            total_slots=len(slots),
            specialty=specialty,
        )
        return slots

    async def book_appointment(
        self,
        provider_id: UUID,
        patient_id: UUID,
        slot_start: datetime,
        specialty: Optional[str] = None,
        doctor_name: Optional[str] = None,
        appointment_type: str = "in_person",
        notes: Optional[str] = None,
    ) -> Dict:
        """Book via HealthLine's own DB."""
        from app.database import AsyncSessionLocal
        from app.models.appointment import Appointment, AppointmentStatus
        from app.services.appointment_service import appointment_service
        from app.schemas.appointment import AppointmentCreate

        async with AsyncSessionLocal() as db:
            data = AppointmentCreate(
                patient_id=patient_id,
                doctor_name=doctor_name,
                specialty=specialty,
                scheduled_at=slot_start,
                duration_minutes=30,
                appointment_type=appointment_type,
                fee=500.0,
                patient_notes=notes,
            )
            appointment = await appointment_service.create_appointment(
                db, provider_id, data
            )

            logger.info(
                "native_hms_appointment_booked",
                appointment_id=str(appointment.id),
                provider_id=str(provider_id),
                patient_id=str(patient_id),
            )
            return {
                "success": True,
                "appointment_id": str(appointment.id),
                "scheduled_at": appointment.scheduled_at.isoformat(),
                "doctor_name": appointment.doctor_name,
                "specialty": appointment.specialty,
                "fee": appointment.fee,
                "queue_number": appointment.queue_number,
            }

    async def cancel_appointment(
        self, provider_id: UUID, appointment_id: str
    ) -> bool:
        from app.database import AsyncSessionLocal
        from app.services.appointment_service import appointment_service

        async with AsyncSessionLocal() as db:
            result = await appointment_service.cancel_appointment(
                db, UUID(appointment_id)
            )
            return result is not None

    async def get_appointment_status(
        self, provider_id: UUID, appointment_id: str
    ) -> Optional[Dict]:
        from app.database import AsyncSessionLocal
        from app.services.appointment_service import appointment_service

        async with AsyncSessionLocal() as db:
            appt = await appointment_service.get_appointment(
                db, UUID(appointment_id)
            )
            if not appt:
                return None
            return {
                "appointment_id": str(appt.id),
                "status": appt.status.value,
                "scheduled_at": appt.scheduled_at.isoformat(),
                "doctor_name": appt.doctor_name,
                "queue_number": appt.queue_number,
            }

    async def check_in_patient(
        self, provider_id: UUID, appointment_id: str
    ) -> bool:
        from app.database import AsyncSessionLocal
        from app.models.appointment import Appointment, AppointmentStatus
        from sqlalchemy.ext.asyncio import AsyncSession

        async with AsyncSessionLocal() as db:
            from app.services.appointment_service import appointment_service
            appt = await appointment_service.get_appointment(
                db, UUID(appointment_id)
            )
            if not appt:
                return False
            appt.status = AppointmentStatus.CHECKED_IN
            appt.checked_in_at = datetime.utcnow()
            await db.commit()
            return True


class HMSAdapterFactory:
    """Factory for HMS adapters based on provider configuration."""

    _adapters: Dict[str, HMSAdapter] = {}

    @classmethod
    def get_adapter(cls, hms_type: str = "healthline_native") -> HMSAdapter:
        if hms_type not in cls._adapters:
            if hms_type == "healthline_native":
                cls._adapters[hms_type] = HealthLineNativeHMS()
            else:
                logger.warning(
                    "unknown_hms_type",
                    hms_type=hms_type,
                    fallback="healthline_native",
                )
                cls._adapters[hms_type] = HealthLineNativeHMS()
        return cls._adapters[hms_type]
