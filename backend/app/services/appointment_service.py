from datetime import datetime, timedelta
from typing import List, Optional
from uuid import UUID

import structlog
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.appointment import Appointment, AppointmentStatus
from app.schemas.appointment import AppointmentCreate, AppointmentUpdate, SlotResponse

logger = structlog.get_logger()

# Default slot configuration
SLOT_DURATION_MINUTES = 30
CLINIC_OPEN_HOUR = 9
CLINIC_CLOSE_HOUR = 18


class AppointmentService:
    async def create_appointment(
        self, db: AsyncSession, provider_id: UUID, data: AppointmentCreate
    ) -> Appointment:
        appointment = Appointment(
            provider_id=provider_id,
            patient_id=data.patient_id,
            doctor_name=data.doctor_name,
            specialty=data.specialty,
            scheduled_at=data.scheduled_at,
            duration_minutes=data.duration_minutes,
            appointment_type=data.appointment_type,
            fee=data.fee,
            patient_notes=data.patient_notes,
            symptoms=data.symptoms,
            status=AppointmentStatus.PENDING,
        )
        db.add(appointment)
        await db.commit()
        await db.refresh(appointment)
        logger.info("appointment_created", appointment_id=str(appointment.id))
        return appointment

    async def get_appointment(
        self, db: AsyncSession, appointment_id: UUID
    ) -> Optional[Appointment]:
        result = await db.execute(
            select(Appointment).where(
                Appointment.id == appointment_id, Appointment.is_deleted == False
            )
        )
        return result.scalar_one_or_none()

    async def update_appointment(
        self, db: AsyncSession, appointment_id: UUID, data: AppointmentUpdate
    ) -> Optional[Appointment]:
        appointment = await self.get_appointment(db, appointment_id)
        if not appointment:
            return None

        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(appointment, field, value)

        await db.commit()
        await db.refresh(appointment)
        logger.info("appointment_updated", appointment_id=str(appointment_id))
        return appointment

    async def cancel_appointment(
        self, db: AsyncSession, appointment_id: UUID
    ) -> Optional[Appointment]:
        appointment = await self.get_appointment(db, appointment_id)
        if not appointment:
            return None

        appointment.status = AppointmentStatus.CANCELLED
        await db.commit()
        await db.refresh(appointment)
        logger.info("appointment_cancelled", appointment_id=str(appointment_id))
        return appointment

    async def get_available_slots(
        self,
        db: AsyncSession,
        provider_id: UUID,
        specialty: Optional[str] = None,
        date: Optional[datetime] = None,
    ) -> List[SlotResponse]:
        """Query available appointment slots for a provider on a given date.

        Checks existing appointments and returns open 30-minute slots
        between clinic open (9 AM) and close (6 PM).
        """
        base_date = date or datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        day_start = base_date.replace(hour=CLINIC_OPEN_HOUR, minute=0, second=0, microsecond=0)
        day_end = base_date.replace(hour=CLINIC_CLOSE_HOUR, minute=0, second=0, microsecond=0)

        # Fetch existing confirmed appointments for this provider on the date
        stmt = select(Appointment).where(
            and_(
                Appointment.provider_id == provider_id,
                Appointment.status.in_([AppointmentStatus.CONFIRMED, AppointmentStatus.PENDING]),
                Appointment.is_deleted == False,
                Appointment.scheduled_at >= day_start,
                Appointment.scheduled_at < day_end,
            )
        )
        result = await db.execute(stmt)
        booked = result.scalars().all()

        # Build set of booked time ranges
        booked_ranges = []
        for appt in booked:
            start = appt.scheduled_at
            duration = appt.duration_minutes or SLOT_DURATION_MINUTES
            end = start + timedelta(minutes=duration)
            booked_ranges.append((start, end))

        # Generate candidate slots
        slots = []
        current = day_start
        while current < day_end:
            slot_end = current + timedelta(minutes=SLOT_DURATION_MINUTES)

            # Check if this slot overlaps any booked range
            is_available = True
            for booked_start, booked_end in booked_ranges:
                if current < booked_end and slot_end > booked_start:
                    is_available = False
                    break

            slots.append(
                SlotResponse(
                    start_time=current,
                    end_time=slot_end,
                    doctor_name="Dr. Sharma",
                    specialty=specialty or "General Physician",
                    fee=500.0,
                    available=is_available,
                )
            )
            current = slot_end

        return slots


appointment_service = AppointmentService()
