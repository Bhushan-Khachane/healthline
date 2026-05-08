import json
from typing import Any, Dict, List

import structlog
from langchain_core.messages import HumanMessage

from app.agents.state import HealthLineState
from app.llm.client import llm_client

logger = structlog.get_logger()

ROUTER_SYSTEM_PROMPT = """You are HealthLine's intent classification engine. Given a patient's WhatsApp message, classify their intent and extract metadata.

Respond ONLY with valid JSON. Do not add markdown formatting, explanations, or anything outside the JSON.

Available intents:
- appointment_book: wants to book a doctor appointment
- appointment_cancel: wants to cancel an existing appointment
- appointment_reschedule: wants to change appointment time
- prescription_upload: sending a prescription image
- medicine_order: wants to order medicines
- medicine_availability: checking if a medicine is available
- report_upload: uploading a lab report
- report_query: asking about a previous report
- report_trend: asking about trends across reports
- ambulance_sos: emergency SOS / needs ambulance
- ambulance_track: tracking an ambulance
- symptom_check: describing symptoms, wants triage
- general_health_query: general health question
- insurance_coverage: asking about insurance coverage
- insurance_preauth: requesting pre-authorization
- health_wallet_query: asking about their health records
- language_change: wants to change language
- telemedicine_request: wants a video consultation
- human_agent_request: wants to talk to a human
- unknown: doesn't match any intent

Urgency levels:
- routine: normal request
- urgent: needs attention soon but not life-threatening
- emergency: life-threatening, needs immediate response

Language codes: en, hi, mr, ta, te, kn, bn, hinglish

Respond in this exact JSON structure:
{
  "intent": "appointment_book",
  "urgency": "routine",
  "language": "en",
  "sentiment": "neutral",
  "confidence": 0.95,
  "extracted_entities": {
    "specialty": "cardiology",
    "preferred_date": "tomorrow",
    "preferred_time": "morning"
  }
}

Few-shot examples for Indian healthcare context:

Example 1:
User: "bhai doctor se milna hai kal subah"
Output: {"intent": "appointment_book", "urgency": "routine", "language": "hinglish", "sentiment": "neutral", "confidence": 0.92, "extracted_entities": {"preferred_date": "tomorrow", "preferred_time": "morning"}}

Example 2:
User: "chest mein bahut dard ho raha hai"
Output: {"intent": "symptom_check", "urgency": "emergency", "language": "hi", "sentiment": "distressed", "confidence": 0.97, "extracted_entities": {"symptoms": ["chest pain"]}}

Example 3:
User: "meri dawai ka order karna hai"
Output: {"intent": "medicine_order", "urgency": "routine", "language": "hi", "sentiment": "neutral", "confidence": 0.88, "extracted_entities": {}}

Example 4:
User: "SOS emergency ambulance needed"
Output: {"intent": "ambulance_sos", "urgency": "emergency", "language": "en", "sentiment": "distressed", "confidence": 0.99, "extracted_entities": {}}

Example 5:
User: "switch to English"
Output: {"intent": "language_change", "urgency": "routine", "language": "en", "sentiment": "neutral", "confidence": 0.95, "extracted_entities": {"target_language": "en"}}
"""


async def router_agent(state: HealthLineState) -> HealthLineState:
    incoming = state.get("incoming_message", "")
    history = state.get("conversation_history", [])
    language = state.get("language", "en")
    patient_id = state.get("patient_id")
    provider_id = state.get("provider_id")

    # Build context from last 5 messages
    context_messages = []
    for msg in history[-5:]:
        if hasattr(msg, "content"):
            role = "user" if isinstance(msg, HumanMessage) else "assistant"
            context_messages.append(f"{role}: {msg.content}")

    context_text = "\n".join(context_messages) if context_messages else "No prior conversation."

    # Include patient/provider context if available
    context_prefix = ""
    if patient_id:
        context_prefix += f"Patient ID: {patient_id}\n"
    if provider_id:
        context_prefix += f"Provider ID: {provider_id}\n"

    prompt = f"""{context_prefix}Conversation history:
{context_text}

Current message: {incoming}

Classify intent and respond with JSON only."""

    try:
        response = await llm_client.reason(
            prompt=prompt,
            system_prompt=ROUTER_SYSTEM_PROMPT,
            temperature=0.1,
        )

        # Clean response - remove markdown code fences if present
        cleaned = response.strip()
        if cleaned.startswith("```json"):
            cleaned = cleaned[7:]
        if cleaned.startswith("```"):
            cleaned = cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()

        result = json.loads(cleaned)

        state["current_intent"] = result.get("intent", "unknown")
        state["urgency_level"] = result.get("urgency", "routine")
        state["language"] = result.get("language", language)
        state["last_agent"] = "router"
        state["current_session_data"] = {
            **state.get("current_session_data", {}),
            "router_confidence": result.get("confidence", 0.0),
            "router_sentiment": result.get("sentiment", "neutral"),
            "extracted_entities": result.get("extracted_entities", {}),
        }

        logger.info(
            "intent_classified",
            intent=state["current_intent"],
            urgency=state["urgency_level"],
            language=state["language"],
            confidence=result.get("confidence"),
            patient_id=patient_id,
            provider_id=provider_id,
        )

    except json.JSONDecodeError as e:
        logger.error("router_json_parse_error", raw_response=response[:200], error=str(e))
        state["current_intent"] = "unknown"
        state["urgency_level"] = "routine"
        state["error"] = "Failed to classify intent"
    except Exception as e:
        logger.error("router_error", error=str(e))
        state["current_intent"] = "unknown"
        state["urgency_level"] = "routine"
        state["error"] = f"Router error: {str(e)}"

    return state
