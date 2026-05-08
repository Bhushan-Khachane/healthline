from typing import Any, Dict

import structlog

from app.agents.state import HealthLineState
from app.llm.client import llm_client

logger = structlog.get_logger()

INSURANCE_SYSTEM_PROMPT = """You are HealthLine's insurance assistant. Help patients with coverage queries and pre-authorization requests.

CRITICAL RULES:
- You provide general information about health insurance processes.
- You help patients understand what documents they need for pre-auth.
- You NEVER guarantee coverage or claim approval.
- You ALWAYS advise contacting their insurance provider for definitive answers.
- You can help draft pre-authorization request letters.

Respond in the patient's preferred language."""


async def insurance_agent(state: HealthLineState) -> HealthLineState:
    incoming = state.get("incoming_message", "")
    language = state.get("language", "en")
    intent = state.get("current_intent", "insurance_coverage")

    prompt = f"""Patient message: {incoming}
Intent: {intent}

Help the patient with their insurance query. Provide clear information about coverage, pre-authorization process, and required documents."""

    try:
        response = await llm_client.reason(
            prompt=prompt,
            system_prompt=INSURANCE_SYSTEM_PROMPT,
            temperature=0.3,
        )
        state["outgoing_message"] = response
        state["outgoing_message_type"] = "text"
        state["last_agent"] = "insurance_agent"
        state["completed"] = True

        state["outgoing_buttons"] = [
            {"id": "download_preauth_template", "title": "📄 Pre-auth Template"},
            {"id": "book_appointment", "title": "🗓️ Book Appointment"},
            {"id": "talk_to_human", "title": "👨‍💼 Talk to Staff"},
        ]

    except Exception as e:
        logger.error("insurance_agent_error", error=str(e))
        state["outgoing_message"] = (
            "I'm sorry, I couldn't process your insurance query right now. "
            "Please contact your insurance provider directly."
        )
        state["outgoing_message_type"] = "text"
        state["error"] = str(e)

    return state
