from typing import Any, Dict

import structlog
from langchain_core.messages import HumanMessage

from app.agents.state import HealthLineState
from app.llm.client import llm_client

logger = structlog.get_logger()

TRIAGE_SYSTEM_PROMPT = """You are HealthLine's triage assistant. Your role is to assess symptoms and guide patients appropriately.

CRITICAL RULES:
- You NEVER diagnose. You NEVER prescribe. You NEVER recommend specific drug dosages.
- You ALWAYS advise consulting a registered doctor for medical decisions.
- If symptoms suggest emergency (chest pain, severe bleeding, unconsciousness, difficulty breathing, severe allergic reaction), you MUST urge immediate emergency care and offer ambulance dispatch.
- For non-emergency symptoms, provide general guidance and suggest appropriate specialist or appointment booking.
- Be empathetic, clear, and concise. Use simple language.

Respond in the patient's preferred language."""


async def triage_agent(state: HealthLineState) -> HealthLineState:
    incoming = state.get("incoming_message", "")
    language = state.get("language", "en")
    history = state.get("conversation_history", [])
    patient_health_wallet = state.get("patient_health_wallet", {})

    context = []
    for msg in history[-3:]:
        if hasattr(msg, "content"):
            role = "Patient" if isinstance(msg, HumanMessage) else "HealthLine"
            context.append(f"{role}: {msg.content}")
    context_text = "\n".join(context) if context else "No prior conversation."

    # Include health wallet context if available
    health_context = ""
    if patient_health_wallet:
        conditions = patient_health_wallet.get("chronic_conditions", [])
        allergies = patient_health_wallet.get("allergies", [])
        medications = patient_health_wallet.get("current_medications", [])
        if conditions or allergies:
            health_context = f"""Patient known conditions: {', '.join(conditions) if conditions else 'None'}
Known allergies: {', '.join(allergies) if allergies else 'None'}
Current medications: {', '.join([m.get('name', str(m)) for m in medications[:5]]) if medications else 'None'}
"""

    prompt = f"""{health_context}Conversation context:
{context_text}

Patient message: {incoming}

Assess the symptoms and provide guidance. If this is an emergency, clearly state that immediate medical attention is needed and offer to dispatch an ambulance."""

    try:
        response = await llm_client.reason(
            prompt=prompt,
            system_prompt=TRIAGE_SYSTEM_PROMPT,
            temperature=0.3,
        )
        state["outgoing_message"] = response
        state["outgoing_message_type"] = "text"
        state["last_agent"] = "triage_agent"
        state["completed"] = True

        # Check if response contains emergency keywords to escalate
        emergency_keywords = ["emergency", "call 108", "ambulance", "rush to hospital", "immediate medical attention"]
        if any(kw in response.lower() for kw in emergency_keywords):
            state["urgency_level"] = "emergency"
            state["outgoing_buttons"] = [
                {"id": "dispatch_ambulance", "title": "🚑 Dispatch Ambulance"},
                {"id": "book_appointment", "title": "🗓️ Book Appointment"},
                {"id": "talk_to_human", "title": "👨‍⚕️ Talk to Doctor"},
            ]

    except Exception as e:
        logger.error("triage_agent_error", error=str(e))
        state["outgoing_message"] = (
            "I'm sorry, I couldn't assess your symptoms right now. "
            "If this is an emergency, please call 108 or visit the nearest hospital immediately."
        )
        state["outgoing_message_type"] = "text"
        state["error"] = str(e)

    return state
