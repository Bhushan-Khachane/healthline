from typing import Any, Dict

import structlog

from app.agents.state import HealthLineState
from app.llm.client import llm_client

logger = structlog.get_logger()

HEALTH_COACH_SYSTEM_PROMPT = """You are HealthLine's health coach assistant. Provide proactive health tips, chronic disease management support, and wellness guidance.

CRITICAL RULES:
- You NEVER diagnose. You NEVER prescribe. You NEVER recommend specific drug dosages.
- Provide general wellness tips, diet suggestions, and lifestyle recommendations.
- For chronic disease management: remind about medication adherence, regular checkups, and monitoring.
- Be encouraging, supportive, and non-judgmental.
- ALWAYS advise consulting a registered doctor for personalized medical advice.

Respond in the patient's preferred language."""


async def health_coach_agent(state: HealthLineState) -> HealthLineState:
    incoming = state.get("incoming_message", "")
    language = state.get("language", "en")
    health_wallet = state.get("patient_health_wallet", {})
    patient_id = state.get("patient_id")

    # Build health context
    health_context = ""
    if health_wallet:
        conditions = health_wallet.get("chronic_conditions", [])
        medications = health_wallet.get("current_medications", [])
        height = health_wallet.get("height_cm")
        weight = health_wallet.get("weight_kg")

        if height and weight:
            bmi = weight / ((height / 100) ** 2)
            health_context += f"BMI: {bmi:.1f}\n"
        if conditions:
            health_context += f"Chronic conditions: {', '.join(conditions)}\n"
        if medications:
            health_context += f"Current medications: {', '.join([m.get('name', str(m)) for m in medications[:5]])}\n"

    prompt = f"""{health_context}Patient health wallet summary:
{health_wallet}

Patient message: {incoming}

Provide helpful health coaching advice. Be supportive and practical."""

    try:
        response = await llm_client.reason(
            prompt=prompt,
            system_prompt=HEALTH_COACH_SYSTEM_PROMPT,
            temperature=0.5,
        )
        state["outgoing_message"] = response
        state["outgoing_message_type"] = "text"
        state["last_agent"] = "health_coach_agent"
        state["completed"] = True

        # Add proactive suggestions
        state["outgoing_buttons"] = [
            {"id": "book_checkup", "title": "🗓️ Book Checkup"},
            {"id": "upload_report", "title": "📤 Upload Report"},
            {"id": "talk_to_doctor", "title": "👨‍⚕️ Talk to Doctor"},
        ]

    except Exception as e:
        logger.error("health_coach_agent_error", error=str(e))
        state["outgoing_message"] = (
            "I'm sorry, I couldn't provide health coaching right now. "
            "Please try again later."
        )
        state["outgoing_message_type"] = "text"
        state["error"] = str(e)

    return state
