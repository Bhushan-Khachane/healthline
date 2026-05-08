import json
import math
from datetime import datetime
from typing import Any, Dict, List

import structlog
from langchain_core.messages import HumanMessage

from app.agents.state import HealthLineState
from app.database import AsyncSessionLocal
from app.llm.client import llm_client
from app.models.ambulance import AmbulanceStatus
from app.services.ambulance_service import ambulance_service
from app.tasks.tracking_tasks import start_ambulance_tracking
import uuid

logger = structlog.get_logger()

EARTH_RADIUS_KM = 6371.0
AVG_AMBULANCE_SPEED_KMH = 35.0  # urban average

AMBULANCE_SYSTEM_PROMPT = """You are HealthLine's emergency ambulance dispatch assistant.

CRITICAL RULES:
- For SOS requests: immediately confirm dispatch and request location if not provided.
- For tracking: provide real-time ETA updates.
- Always stay calm, clear, and urgent but not panicked.
- If location is not shared, request it explicitly.
- Provide first aid instructions while ambulance is en route if applicable.
- NEVER delay emergency response for non-critical information.

Respond in the patient's preferred language."""


def _haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate distance in km between two lat/lng points."""
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return EARTH_RADIUS_KM * c


def _estimate_eta(distance_km: float, speed_kmh: float = AVG_AMBULANCE_SPEED_KMH) -> int:
    """Estimate ETA in minutes given distance and speed."""
    if distance_km <= 0:
        return 2
    return max(2, int((distance_km / speed_kmh) * 60))


async def _generate_first_aid_instructions(
    symptom_context: str, emergency_data: Dict[str, Any], language: str
) -> List[str]:
    """Use LLM to generate symptom-specific first-aid instructions."""
    if not symptom_context or symptom_context.strip() in ("ambulance", "sos", "help", ""):
        return [
            "• Keep the patient calm and comfortable",
            "• Do not give food or drink if unconscious",
            "• Keep airways open",
            "• Apply pressure to any bleeding wounds",
            "• Do not move the patient if spinal injury suspected",
        ]

    prompt = f"""Patient emergency context:
- Symptoms / situation: {symptom_context}
- Blood Group: {emergency_data.get('blood_group', 'Unknown')}
- Allergies: {', '.join(emergency_data.get('allergies', [])[:3]) or 'None known'}
- Conditions: {', '.join(emergency_data.get('conditions', [])[:3]) or 'None known'}

Provide 5-7 concise first-aid instructions for the bystander while waiting for an ambulance. Be practical, safe, and calm. Do not diagnose. Each instruction should be one bullet point starting with "• ". Respond in language: {language}."""

    try:
        response = await llm_client.reason(
            prompt=prompt,
            system_prompt="You are an emergency first-aid advisor. Provide only safe, standard first-aid steps.",
            temperature=0.1,
        )
        lines = [line.strip() for line in response.strip().splitlines() if line.strip().startswith("•")]
        if lines:
            return lines
    except Exception as e:
        logger.warning("first_aid_generation_failed", error=str(e))

    return [
        "• Keep the patient calm and comfortable",
        "• Do not give food or drink if unconscious",
        "• Keep airways open",
        "• Apply pressure to any bleeding wounds",
        "• Do not move the patient if spinal injury suspected",
    ]


async def ambulance_agent(state: HealthLineState) -> HealthLineState:
    incoming = state.get("incoming_message", "")
    language = state.get("language", "en")
    intent = state.get("current_intent", "ambulance_sos")
    latitude = state.get("latitude")
    longitude = state.get("longitude")
    history = state.get("conversation_history", [])
    provider_id = state.get("provider_id")
    patient_id = state.get("patient_id")

    context = []
    for msg in history[-3:]:
        if hasattr(msg, "content"):
            role = "Patient" if isinstance(msg, HumanMessage) else "HealthLine"
            context.append(f"{role}: {msg.content}")
    context_text = "\n".join(context) if context else "No prior conversation."

    # Handle cancel SOS button
    if state.get("button_id") == "cancel_sos" or intent == "ambulance_cancel":
        try:
            async with AsyncSessionLocal() as db:
                from app.models.ambulance import Ambulance
                from sqlalchemy import select

                # Find ambulance currently dispatched to this patient
                if patient_id:
                    stmt = select(Ambulance).where(
                        Ambulance.current_patient_id == uuid.UUID(patient_id),
                        Ambulance.status.in_([AmbulanceStatus.DISPATCHED, AmbulanceStatus.EN_ROUTE]),
                    )
                    result = await db.execute(stmt)
                    amb = result.scalar_one_or_none()
                    if amb:
                        amb.status = AmbulanceStatus.AVAILABLE
                        amb.current_patient_id = None
                        amb.dispatch_time = None
                        amb.eta_minutes = None
                        await db.commit()

                state["outgoing_message"] = (
                    "Your SOS request has been cancelled. "
                    "If you still need help, send SOS again. Stay safe."
                )
                state["outgoing_message_type"] = "text"
                state["last_agent"] = "ambulance_agent"
                state["completed"] = True
                return state
        except Exception as e:
            logger.error("cancel_sos_failed", error=str(e))
            state["outgoing_message"] = "Unable to cancel SOS. Please call 108 if no longer needed."
            state["outgoing_message_type"] = "text"
            state["last_agent"] = "ambulance_agent"
            state["completed"] = True
            return state

    # Handle contact driver button
    if state.get("button_id") == "contact_driver" or intent == "ambulance_contact_driver":
        try:
            async with AsyncSessionLocal() as db:
                from app.models.ambulance import Ambulance
                from sqlalchemy import select

                driver_name = "Assigned"
                driver_phone = "N/A"
                if patient_id:
                    stmt = select(Ambulance).where(
                        Ambulance.current_patient_id == uuid.UUID(patient_id),
                        Ambulance.status.in_([AmbulanceStatus.DISPATCHED, AmbulanceStatus.EN_ROUTE]),
                    )
                    result = await db.execute(stmt)
                    amb = result.scalar_one_or_none()
                    if amb:
                        driver_name = amb.driver_name or "Assigned"
                        driver_phone = amb.driver_phone or "N/A"

                state["outgoing_message"] = (
                    f"📞 Driver Contact\n\n"
                    f"Name: {driver_name}\n"
                    f"Phone: {driver_phone}\n\n"
                    f"If unreachable, call 108 immediately."
                )
                state["outgoing_message_type"] = "text"
                state["last_agent"] = "ambulance_agent"
                state["completed"] = True
                return state
        except Exception as e:
            logger.error("contact_driver_failed", error=str(e))
            state["outgoing_message"] = "Unable to fetch driver details. Please call 108 if urgent."
            state["outgoing_message_type"] = "text"
            state["last_agent"] = "ambulance_agent"
            state["completed"] = True
            return state

    # If SOS but no location, request it
    if intent == "ambulance_sos" and (latitude is None or longitude is None):
        state["outgoing_message"] = (
            "🚨 Emergency received. Please share your current location so we can dispatch "
            "the nearest ambulance immediately.\n\n"
            "To share location: tap the 📎 (attachment) button → Location → Send Your Current Location"
        )
        state["outgoing_message_type"] = "text"
        state["last_agent"] = "ambulance_agent"
        state["completed"] = True
        return state

    # Handle actual SOS dispatch
    if intent == "ambulance_sos" and latitude and longitude and provider_id:
        try:
            async with AsyncSessionLocal() as db:
                ambulances = await ambulance_service.find_nearest_ambulances(
                    db, latitude, longitude, limit=3
                )

                if ambulances:
                    nearest = ambulances[0]

                    # Get patient emergency data if available
                    emergency_data = {}
                    if patient_id:
                        emergency_data = await ambulance_service.get_patient_emergency_data(
                            db, uuid.UUID(patient_id)
                        )

                    # Dispatch the ambulance
                    if patient_id:
                        dispatched = await ambulance_service.dispatch_ambulance(
                            db,
                            uuid.UUID(str(nearest.id)),
                            uuid.UUID(patient_id),
                            latitude,
                            longitude,
                        )
                    else:
                        dispatched = nearest

                    if dispatched:
                        # Determine ambulance location (current or base)
                        amb_lat = getattr(nearest, "current_latitude", None) or getattr(nearest, "base_latitude", None)
                        amb_lon = getattr(nearest, "current_longitude", None) or getattr(nearest, "base_longitude", None)

                        if amb_lat is not None and amb_lon is not None and latitude is not None and longitude is not None:
                            distance_km = _haversine_distance(latitude, longitude, float(amb_lat), float(amb_lon))
                            eta_minutes = _estimate_eta(distance_km)
                        else:
                            distance_km = None
                            eta_minutes = None

                        # Start tracking task
                        start_ambulance_tracking.delay(
                            ambulance_id=str(nearest.id),
                            patient_phone=state.get("phone_number", ""),
                        )

                        # Build emergency context message
                        lines = [
                            "🚑 AMBULANCE DISPATCHED",
                            "",
                            f"Vehicle: {nearest.vehicle_number}",
                            f"Driver: {nearest.driver_name or 'Assigned'} | {nearest.driver_phone or 'N/A'}",
                            f"Vehicle Type: {nearest.vehicle_type.value if nearest.vehicle_type else 'Basic'}",
                            "",
                        ]

                        if distance_km is not None:
                            lines.append(f"📍 Distance: {distance_km:.1f} km")
                        if eta_minutes is not None:
                            lines.append(f"⏱️ ETA: ~{eta_minutes} minutes")
                        else:
                            lines.append("⏱️ ETA: Calculating... You'll receive updates every 60 seconds.")

                        if emergency_data.get("blood_group"):
                            lines.append(f"🩸 Blood Group: {emergency_data['blood_group']}")
                        if emergency_data.get("allergies"):
                            lines.append(f"⚠️ Allergies: {', '.join(emergency_data['allergies'][:3])}")
                        if emergency_data.get("conditions"):
                            lines.append(f"🏥 Conditions: {', '.join(emergency_data['conditions'][:3])}")

                        lines.extend([
                            "",
                            "🆘 While you wait:",
                        ])

                        # Generate symptom-specific first-aid instructions using LLM
                        first_aid = await _generate_first_aid_instructions(
                            symptom_context=incoming or context_text,
                            emergency_data=emergency_data,
                            language=language,
                        )
                        lines.extend(first_aid)

                        state["outgoing_message"] = "\n".join(lines)
                        state["outgoing_message_type"] = "text"
                        state["outgoing_buttons"] = [
                            {"id": "track_ambulance", "title": "📍 Track Ambulance"},
                            {"id": "contact_driver", "title": "📞 Contact Driver"},
                            {"id": "cancel_sos", "title": "❌ Cancel"},
                        ]
                    else:
                        state["outgoing_message"] = (
                            "🚨 All ambulances are currently busy. "
                            "We're contacting the nearest available unit.\n\n"
                            "⏱️ Expected wait: 5-10 minutes\n\n"
                            "If this is life-threatening, please call 108 immediately."
                        )
                        state["outgoing_message_type"] = "text"
                else:
                    state["outgoing_message"] = (
                        "🚨 No ambulances are currently available in your area.\n\n"
                        "Please call 108 immediately for government emergency services.\n"
                        "We're also contacting partner hospitals for backup."
                    )
                    state["outgoing_message_type"] = "text"

                state["last_agent"] = "ambulance_agent"
                state["completed"] = True
                return state

        except Exception as e:
            logger.error("ambulance_dispatch_failed", error=str(e))

    # Handle tracking request
    if intent == "ambulance_track" or state.get("button_id") == "track_ambulance":
        try:
            async with AsyncSessionLocal() as db:
                from app.models.ambulance import Ambulance
                from sqlalchemy import select

                amb = None
                if patient_id:
                    stmt = select(Ambulance).where(
                        Ambulance.current_patient_id == uuid.UUID(patient_id),
                        Ambulance.status.in_([AmbulanceStatus.DISPATCHED, AmbulanceStatus.EN_ROUTE]),
                    )
                    result = await db.execute(stmt)
                    amb = result.scalar_one_or_none()

                if amb and amb.current_latitude is not None and amb.current_longitude is not None and latitude is not None and longitude is not None:
                    distance_km = _haversine_distance(
                        latitude, longitude, float(amb.current_latitude), float(amb.current_longitude)
                    )
                    eta_minutes = _estimate_eta(distance_km)
                    maps_url = f"https://maps.google.com/?q={amb.current_latitude},{amb.current_longitude}"

                    state["outgoing_message"] = (
                        f"📍 Ambulance Tracking\n\n"
                        f"Distance: {distance_km:.1f} km\n"
                        f"⏱️ ETA: ~{eta_minutes} minutes\n\n"
                        f"📌 Live Location: {maps_url}\n\n"
                        f"Driver: {amb.driver_name or 'Assigned'} | {amb.driver_phone or 'N/A'}\n\n"
                        f"You'll receive automatic updates every 60 seconds."
                    )
                else:
                    state["outgoing_message"] = (
                        "📍 Ambulance Tracking\n\n"
                        "Your ambulance is on the way. You'll receive automatic updates every 60 seconds.\n\n"
                        f"Last update: Vehicle assigned, en route to pickup location."
                    )

                state["outgoing_message_type"] = "text"
                state["outgoing_buttons"] = [
                    {"id": "refresh_tracking", "title": "🔄 Refresh"},
                    {"id": "contact_driver", "title": "📞 Contact Driver"},
                ]
                state["last_agent"] = "ambulance_agent"
                state["completed"] = True
                return state
        except Exception as e:
            logger.error("ambulance_tracking_failed", error=str(e))
            state["outgoing_message"] = (
                "📍 Ambulance Tracking\n\n"
                "Your ambulance is on the way. You'll receive automatic updates every 60 seconds.\n\n"
                "Last update: En route to your location."
            )
            state["outgoing_message_type"] = "text"
            state["outgoing_buttons"] = [
                {"id": "refresh_tracking", "title": "🔄 Refresh"},
                {"id": "contact_driver", "title": "📞 Contact Driver"},
            ]
            state["last_agent"] = "ambulance_agent"
            state["completed"] = True
            return state

    # Fallback to LLM
    prompt = f"""Conversation context:
{context_text}

Patient intent: {intent}
Location: {latitude}, {longitude}
Provider ID: {provider_id}
Patient ID: {patient_id}

Current message: {incoming}

Handle the emergency request. Confirm dispatch details, provide ETA, and offer first aid if needed."""

    try:
        response = await llm_client.reason(
            prompt=prompt,
            system_prompt=AMBULANCE_SYSTEM_PROMPT,
            temperature=0.1,
        )
        state["outgoing_message"] = response
        state["outgoing_message_type"] = "text"
        state["last_agent"] = "ambulance_agent"
        state["completed"] = True

    except Exception as e:
        logger.error("ambulance_agent_error", error=str(e))
        state["outgoing_message"] = (
            "🚨 Emergency assistance is being arranged. Please call 108 immediately "
            "if the situation is life-threatening. Help is on the way."
        )
        state["outgoing_message_type"] = "text"
        state["error"] = str(e)

    return state
