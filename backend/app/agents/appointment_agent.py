import json
import re
from datetime import datetime, timedelta
from typing import Any, Dict, Optional
from uuid import UUID

import structlog
from langchain_core.messages import HumanMessage
from sqlalchemy import select

from app.agents.state import HealthLineState
from app.database import AsyncSessionLocal
from app.llm.client import llm_client
from app.models.appointment import Appointment, AppointmentStatus
from app.schemas.appointment import AppointmentUpdate
from app.services.hms_adapter import HMSAdapterFactory
from app.services.appointment_service import appointment_service
from app.tasks.reminder_tasks import schedule_appointment_reminders

logger = structlog.get_logger()

APPOINTMENT_SYSTEM_PROMPT = """You are HealthLine's appointment booking assistant. Help patients book, cancel, or reschedule appointments.

CRITICAL RULES:
- You NEVER diagnose. You NEVER prescribe.
- For booking: ask for specialty/doctor preference, preferred date/time, and location if needed.
- Always confirm details before finalizing.
- If no slots are available, suggest alternatives (next available date, different doctor).
- For cancellation: verify the appointment details and confirm with the patient.
- For rescheduling: cancel the old slot first, then book the new one.
- Respond in the patient's preferred language. Be helpful and organized."""


def _parse_natural_date(text: str) -> Optional[datetime]:
    """Parse natural language dates like today, tomorrow, next week, Monday."""
    if not text:
        return None
    text = text.lower().strip()
    today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)

    if text in ("today", "now"):
        return today
    if text == "tomorrow":
        return today + timedelta(days=1)
    if text == "next week":
        return today + timedelta(days=7)
    if text in ("day after tomorrow", "day_after_tomorrow"):
        return today + timedelta(days=2)

    days = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
    if text in days:
        target = days.index(text)
        current = today.weekday()
        delta = (target - current) % 7
        if delta == 0:
            delta = 7
        return today + timedelta(days=delta)

    for day in days:
        if text == f"next {day}":
            target = days.index(day)
            current = today.weekday()
            delta = (target - current) % 7
            if delta <= 0:
                delta += 7
            return today + timedelta(days=delta)

    patterns = [
        (r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})", "dmy"),
        (r"(\d{4})[/-](\d{1,2})[/-](\d{1,2})", "ymd"),
    ]
    for pattern, fmt in patterns:
        match = re.search(pattern, text)
        if match:
            try:
                if fmt == "dmy":
                    d, m, y = map(int, match.groups())
                    return datetime(y, m, d)
                elif fmt == "ymd":
                    y, m, d = map(int, match.groups())
                    return datetime(y, m, d)
            except ValueError:
                pass

    return None


async def appointment_agent(state: HealthLineState) -> HealthLineState:
    incoming = state.get("incoming_message", "")
    language = state.get("language", "en")
    intent = state.get("current_intent", "appointment_book")
    history = state.get("conversation_history", [])
    session_data = state.get("current_session_data", {})
    provider_id = state.get("provider_id")
    patient_id = state.get("patient_id")
    button_id = state.get("button_id", "")

    # Build conversation context
    context = []
    for msg in history[-5:]:
        if hasattr(msg, "content"):
            role = "Patient" if isinstance(msg, HumanMessage) else "HealthLine"
            context.append(f"{role}: {msg.content}")
    context_text = "\n".join(context) if context else "No prior conversation."

    entities = session_data.get("extracted_entities", {})

    # 0. Handle explicit booking confirmation
    if intent == "appointment_book" and session_data.get("pending_booking"):
        incoming_lower = (incoming or "").lower()
        if button_id == "confirm_booking" or any(
            w in incoming_lower for w in ["yes", "confirm", "ok", "book it"]
        ):
            selected = session_data["pending_booking"]
            if selected and provider_id and patient_id:
                try:
                    hms = HMSAdapterFactory.get_adapter("healthline_native")
                    result = await hms.book_appointment(
                        provider_id=UUID(provider_id),
                        patient_id=UUID(patient_id),
                        slot_start=datetime.fromisoformat(selected["start_time"]),
                        specialty=selected.get("specialty"),
                        doctor_name=selected.get("doctor_name"),
                    )

                    if result.get("success"):
                        schedule_appointment_reminders.delay(
                            appointment_id=result["appointment_id"],
                            patient_phone=state.get("phone_number", ""),
                            scheduled_at_iso=result["scheduled_at"],
                            doctor_name=result["doctor_name"],
                            provider_phone_number_id=state.get("provider_id", ""),
                        )

                        state["outgoing_message"] = (
                            f"✅ Appointment Confirmed!\n\n"
                            f"Doctor: {result['doctor_name']}\n"
                            f"Date: {selected['start_time']}\n"
                            f"Specialty: {result['specialty']}\n"
                            f"Fee: ₹{result['fee']:.0f}\n"
                            f"Queue #: {result.get('queue_number', 'TBD')}\n\n"
                            f"Please arrive 15 minutes early. You'll receive reminders 24h and 2h before."
                        )
                        state["current_session_data"] = {
                            **session_data,
                            "pending_booking": None,
                            "available_slots": None,
                            "reschedule_appointment_id": None,
                            "reschedule_specialty": None,
                            "reschedule_doctor_name": None,
                        }
                    else:
                        state["outgoing_message"] = "Sorry, we couldn't confirm your booking. Please try again."
                    state["outgoing_message_type"] = "text"
                    state["last_agent"] = "appointment_agent"
                    state["completed"] = True
                    return state
                except Exception as e:
                    logger.error("appointment_booking_failed", error=str(e))
                    state["outgoing_message"] = "Sorry, booking failed. Please try again."
                    state["outgoing_message_type"] = "text"
                    state["last_agent"] = "appointment_agent"
                    state["completed"] = True
                    return state
        elif button_id == "cancel_booking" or any(
            w in incoming_lower for w in ["no", "cancel", "don't", "dont"]
        ):
            state["outgoing_message"] = "Booking cancelled. Let me know if you'd like to check other slots."
            state["outgoing_message_type"] = "text"
            state["current_session_data"] = {
                **session_data,
                "pending_booking": None,
                "available_slots": None,
            }
            state["last_agent"] = "appointment_agent"
            state["completed"] = True
            return state
        else:
            state["outgoing_message"] = "Please confirm: would you like to book this appointment?"
            state["outgoing_message_type"] = "text"
            state["outgoing_buttons"] = [
                {"id": "confirm_booking", "title": "Yes, Confirm"},
                {"id": "cancel_booking", "title": "No, Cancel"},
            ]
            state["last_agent"] = "appointment_agent"
            state["completed"] = True
            return state

    # 1. Handle actual cancellation action
    if intent == "appointment_cancel" and button_id.startswith("cancel_"):
        appointment_id = button_id.replace("cancel_", "")
        if appointment_id:
            try:
                async with AsyncSessionLocal() as db:
                    cancelled = await appointment_service.cancel_appointment(db, UUID(appointment_id))
                    if cancelled:
                        state["outgoing_message"] = (
                            f"✅ Appointment with {cancelled.doctor_name} on "
                            f"{cancelled.scheduled_at.strftime('%d %b, %I:%M %p')} has been cancelled."
                        )
                    else:
                        state["outgoing_message"] = "Sorry, we couldn't find that appointment to cancel."
                    state["outgoing_message_type"] = "text"
                    state["last_agent"] = "appointment_agent"
                    state["completed"] = True
                    return state
            except Exception as e:
                logger.error("appointment_cancel_failed", error=str(e))
                state["outgoing_message"] = "Sorry, cancellation failed. Please try again or contact the clinic."
                state["outgoing_message_type"] = "text"
                state["last_agent"] = "appointment_agent"
                state["completed"] = True
                return state

    # 2. Handle reschedule selection -> store old appt and show slots
    if intent == "appointment_reschedule" and button_id.startswith("reschedule_"):
        appointment_id = button_id.replace("reschedule_", "")
        if appointment_id and patient_id:
            try:
                async with AsyncSessionLocal() as db:
                    stmt = select(Appointment).where(
                        Appointment.id == UUID(appointment_id),
                        Appointment.patient_id == UUID(patient_id),
                        Appointment.is_deleted == False,
                    )
                    result = await db.execute(stmt)
                    old_appt = result.scalar_one_or_none()
                    if old_appt:
                        state["current_session_data"] = {
                            **session_data,
                            "reschedule_appointment_id": appointment_id,
                            "reschedule_specialty": old_appt.specialty,
                            "reschedule_doctor_name": old_appt.doctor_name,
                            "available_slots": None,
                            "pending_booking": None,
                        }
                        state["outgoing_message"] = (
                            f"Let's reschedule your appointment with {old_appt.doctor_name} "
                            f"({old_appt.specialty or 'General'}). Here are the available slots:"
                        )
                        intent = "appointment_book"
                    else:
                        state["outgoing_message"] = "Sorry, we couldn't find that appointment."
                        state["outgoing_message_type"] = "text"
                        state["last_agent"] = "appointment_agent"
                        state["completed"] = True
                        return state
            except Exception as e:
                logger.error("appointment_reschedule_lookup_failed", error=str(e))
                state["outgoing_message"] = "Sorry, something went wrong. Please try again."
                state["outgoing_message_type"] = "text"
                state["last_agent"] = "appointment_agent"
                state["completed"] = True
                return state

    # 3. For booking flow with enough info, query actual slots
    if intent == "appointment_book" and provider_id and patient_id:
        specialty = entities.get("specialty") or session_data.get("reschedule_specialty")
        preferred_date_str = entities.get("preferred_date")

        preferred_date = _parse_natural_date(preferred_date_str) if preferred_date_str else None
        if not preferred_date and session_data.get("reschedule_appointment_id"):
            preferred_date = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)

        try:
            hms = HMSAdapterFactory.get_adapter("healthline_native")
            slots = await hms.get_available_slots(
                provider_id=UUID(provider_id),
                specialty=specialty,
                date=preferred_date,
            )

            available_slots = [s for s in slots if s.available]

            if available_slots:
                sections = [{
                    "title": "Available Slots",
                    "rows": [
                        {
                            "id": f"slot_{i}_{s.start_time.isoformat()}",
                            "title": f"{s.start_time.strftime('%I:%M %p')} - {s.doctor_name}",
                            "description": f"{s.specialty} | ₹{s.fee:.0f}",
                        }
                        for i, s in enumerate(available_slots[:10])
                    ],
                }]

                state["outgoing_message"] = (
                    f"Here are the available appointment slots for you:\n"
                    f"Please select one to confirm your booking."
                )
                state["outgoing_message_type"] = "list"
                state["outgoing_list"] = {
                    "header": "Book Appointment",
                    "button_label": "Select Slot",
                    "sections": sections,
                }
                state["last_agent"] = "appointment_agent"
                state["completed"] = True

                state["current_session_data"] = {
                    **session_data,
                    "available_slots": [
                        {
                            "start_time": s.start_time.isoformat(),
                            "doctor_name": s.doctor_name,
                            "specialty": s.specialty,
                            "fee": s.fee,
                        }
                        for s in available_slots[:10]
                    ],
                }
                return state
            else:
                state["outgoing_message"] = (
                    "Sorry, no slots are available for the requested date. "
                    "Would you like to check another date or doctor?"
                )
                state["outgoing_message_type"] = "text"
                state["outgoing_buttons"] = [
                    {"id": "check_next_day", "title": "Next Day"},
                    {"id": "check_next_week", "title": "Next Week"},
                    {"id": "talk_to_human", "title": "Talk to Staff"},
                ]
                state["last_agent"] = "appointment_agent"
                state["completed"] = True
                return state
        except Exception as e:
            logger.error("appointment_slot_query_failed", error=str(e))

    # 4. Handle slot selection (from interactive message)
    if intent == "appointment_book" and session_data.get("available_slots"):
        if button_id or (incoming and "slot_" in incoming):
            selected = None
            for slot in session_data["available_slots"]:
                if slot["start_time"] in incoming or (button_id and slot["start_time"] in button_id):
                    selected = slot
                    break

            if selected and provider_id and patient_id:
                old_appt_id = session_data.get("reschedule_appointment_id")
                if old_appt_id:
                    try:
                        async with AsyncSessionLocal() as db:
                            update_data = AppointmentUpdate(
                                scheduled_at=datetime.fromisoformat(selected["start_time"]),
                                doctor_name=selected.get("doctor_name"),
                                specialty=selected.get("specialty"),
                                status=AppointmentStatus.RESCHEDULED,
                            )
                            updated = await appointment_service.update_appointment(
                                db, UUID(old_appt_id), update_data
                            )
                            if updated:
                                state["outgoing_message"] = (
                                    f"✅ Appointment Rescheduled!\n\n"
                                    f"Doctor: {updated.doctor_name}\n"
                                    f"New Date: {selected['start_time']}\n"
                                    f"Specialty: {updated.specialty}\n"
                                    f"Please arrive 15 minutes early."
                                )
                            else:
                                state["outgoing_message"] = "Sorry, we couldn't reschedule that appointment."
                            state["outgoing_message_type"] = "text"
                            state["current_session_data"] = {
                                **session_data,
                                "reschedule_appointment_id": None,
                                "reschedule_specialty": None,
                                "reschedule_doctor_name": None,
                                "available_slots": None,
                                "pending_booking": None,
                            }
                            state["last_agent"] = "appointment_agent"
                            state["completed"] = True
                            return state
                    except Exception as e:
                        logger.error("appointment_reschedule_failed", error=str(e))
                        state["outgoing_message"] = "Sorry, rescheduling failed. Please try again."
                        state["outgoing_message_type"] = "text"
                        state["last_agent"] = "appointment_agent"
                        state["completed"] = True
                        return state

                # Normal booking: explicit confirmation step
                state["current_session_data"] = {
                    **session_data,
                    "pending_booking": selected,
                }
                state["outgoing_message"] = (
                    f"Please confirm your appointment:\n\n"
                    f"Doctor: {selected['doctor_name']}\n"
                    f"Date & Time: {selected['start_time']}\n"
                    f"Specialty: {selected.get('specialty', 'General')}\n"
                    f"Fee: ₹{selected['fee']:.0f}\n\n"
                    f"Would you like to proceed?"
                )
                state["outgoing_message_type"] = "text"
                state["outgoing_buttons"] = [
                    {"id": "confirm_booking", "title": "Yes, Confirm"},
                    {"id": "cancel_booking", "title": "No, Cancel"},
                ]
                state["last_agent"] = "appointment_agent"
                state["completed"] = True
                return state

    # 5. Handle cancellation and reschedule listing
    if intent in ("appointment_cancel", "appointment_reschedule"):
        if patient_id:
            try:
                async with AsyncSessionLocal() as db:
                    stmt = select(Appointment).where(
                        Appointment.patient_id == UUID(patient_id),
                        Appointment.status.in_([AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED]),
                        Appointment.is_deleted == False,
                    ).order_by(Appointment.scheduled_at)
                    result = await db.execute(stmt)
                    upcoming = result.scalars().all()

                    if upcoming:
                        if intent == "appointment_cancel":
                            sections = [{
                                "title": "Upcoming Appointments",
                                "rows": [
                                    {
                                        "id": f"cancel_{str(a.id)}",
                                        "title": f"{a.doctor_name} - {a.scheduled_at.strftime('%d %b, %I:%M %p')}",
                                        "description": a.specialty or "General",
                                    }
                                    for a in upcoming[:5]
                                ],
                            }]
                            state["outgoing_message"] = "Select the appointment you want to cancel:"
                            state["outgoing_message_type"] = "list"
                            state["outgoing_list"] = {
                                "header": "Cancel Appointment",
                                "button_label": "Select",
                                "sections": sections,
                            }
                        else:
                            sections = [{
                                "title": "Reschedule",
                                "rows": [
                                    {
                                        "id": f"reschedule_{str(a.id)}",
                                        "title": f"{a.doctor_name} - {a.scheduled_at.strftime('%d %b, %I:%M %p')}",
                                        "description": a.specialty or "General",
                                    }
                                    for a in upcoming[:5]
                                ],
                            }]
                            state["outgoing_message"] = "Select the appointment to reschedule:"
                            state["outgoing_message_type"] = "list"
                            state["outgoing_list"] = {
                                "header": "Reschedule",
                                "button_label": "Select",
                                "sections": sections,
                            }

                        state["last_agent"] = "appointment_agent"
                        state["completed"] = True
                        return state
                    else:
                        state["outgoing_message"] = "You have no upcoming appointments to cancel or reschedule."
                        state["outgoing_message_type"] = "text"
                        state["last_agent"] = "appointment_agent"
                        state["completed"] = True
                        return state
            except Exception as e:
                logger.error("appointment_lookup_failed", error=str(e))

    # Fallback to LLM for conversational handling
    prompt = f"""Conversation context:
{context_text}

Patient intent: {intent}
Extracted entities: {entities}
Provider ID: {provider_id}
Patient ID: {patient_id}

Current message: {incoming}

Help the patient with their appointment request. Ask for missing details if needed."""

    try:
        response = await llm_client.reason(
            prompt=prompt,
            system_prompt=APPOINTMENT_SYSTEM_PROMPT,
            temperature=0.3,
        )
        state["outgoing_message"] = response
        state["outgoing_message_type"] = "text"
        state["last_agent"] = "appointment_agent"
        state["completed"] = True

    except Exception as e:
        logger.error("appointment_agent_error", error=str(e))
        state["outgoing_message"] = (
            "I'm sorry, I couldn't process your appointment request right now. "
            "Please try again or contact the clinic directly."
        )
        state["outgoing_message_type"] = "text"
        state["error"] = str(e)

    return state
