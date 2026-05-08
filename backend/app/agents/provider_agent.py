from typing import Any, Dict, List

import structlog

from app.llm.client import llm_client

logger = structlog.get_logger()


class ProviderAgent:
    """
    AI agent that runs a specific provider's WhatsApp account.
    Loaded with provider's: specialty, services, timing, fees, doctors list,
    location, policies, FAQs, medicine inventory (for pharmacies).

    Responds AS the provider — messages feel like their staff is replying.
    Uses the existing LangGraph compiled_graph with a provider-specific system prompt.
    """

    async def handle_message(
        self,
        provider_id: str,
        patient_message: str,
        conversation_history: List[Dict[str, str]],
        provider_config: Dict[str, Any],
    ) -> str:
        system_prompt = self._build_system_prompt(provider_config)

        # Build LangGraph state for provider mode
        from app.agents.state import HealthLineState

        state: HealthLineState = {
            "patient_id": None,
            "provider_id": provider_id,
            "phone_number": provider_config.get("whatsapp_number"),
            "conversation_history": [],
            "current_intent": "general_query",
            "patient_health_wallet": {},
            "current_session_data": {"provider_config": provider_config},
            "language": provider_config.get("language", "en"),
            "urgency_level": "routine",
            "requires_human": False,
            "pending_confirmation": None,
            "last_agent": "provider_agent",
            "incoming_message": patient_message,
            "outgoing_message": None,
            "outgoing_message_type": "text",
            "outgoing_buttons": None,
            "outgoing_list": None,
            "media_id": None,
            "media_type": None,
            "media_caption": None,
            "document_filename": None,
            "latitude": None,
            "longitude": None,
            "button_id": None,
            "button_title": None,
            "list_id": None,
            "list_title": None,
            "error": None,
            "completed": False,
            "retry_count": 0,
        }

        # Inject provider system prompt into conversation_history
        # The router_agent uses conversation_history to build the LLM prompt
        state["conversation_history"] = [
            {"role": "system", "content": system_prompt},
            *[
                {"role": msg.get("role", "user"), "content": msg.get("content", "")}
                for msg in conversation_history
            ],
            {"role": "user", "content": patient_message},
        ]

        try:
            # Run through compiled graph with provider-specific thread
            from app.agents.graph import compiled_graph

            result = await compiled_graph.ainvoke(
                state,
                config={
                    "configurable": {
                        "thread_id": f"provider-{provider_id}",
                        "system_prompt": system_prompt,
                    }
                },
            )
            response = result.get(
                "outgoing_message",
                "Thank you for contacting us. Our team will assist you shortly.",
            )

            # Check if human handoff was triggered
            if result.get("requires_human"):
                logger.info(
                    "provider_agent_human_handoff",
                    provider_id=provider_id,
                    patient_message=patient_message,
                )

            return response
        except Exception as e:
            logger.error(
                "provider_agent_graph_error",
                provider_id=provider_id,
                error=str(e),
            )
            # Fallback: direct LLM call if graph fails
            return await self._fallback_llm(
                patient_message, conversation_history, system_prompt
            )

    async def _fallback_llm(
        self,
        patient_message: str,
        conversation_history: List[Dict[str, str]],
        system_prompt: str,
    ) -> str:
        """Direct LLM fallback when graph is unavailable."""
        messages: List[Dict[str, str]] = []
        messages.append({"role": "system", "content": system_prompt})
        messages.extend(conversation_history)
        messages.append({"role": "user", "content": patient_message})

        try:
            response = await llm_client.reason(
                prompt=patient_message,
                context=messages[1:],
                system_prompt=system_prompt,
                temperature=0.4,
            )
            return response
        except Exception as e:
            logger.error("provider_agent_fallback_error", error=str(e))
            return (
                "Thank you for your message. Our team will get back to you shortly. "
                "For urgent matters, please call the clinic directly."
            )

    def _build_system_prompt(self, provider_config: Dict[str, Any]) -> str:
        name = provider_config.get("name", "the clinic")
        specialty = provider_config.get("specialty", "General Medicine")
        services = provider_config.get("services", "consultations")
        timing = provider_config.get("timing", "9 AM to 5 PM")
        fees = provider_config.get("fees", "as per standard rates")
        doctors = provider_config.get("doctors", "our doctors")
        address = provider_config.get("address", "our location")
        policies = provider_config.get("policies", "standard policies")
        language = provider_config.get("language", "English")
        inventory = provider_config.get("inventory", {})

        prompt = (
            f"You are the WhatsApp assistant for {name}.\n"
            f"Specialty: {specialty}\n"
            f"Services offered: {services}\n"
            f"Operating hours: {timing}\n"
            f"Fee structure: {fees}\n"
            f"Doctors: {doctors}\n"
            f"Address: {address}\n"
            f"Policies: {policies}\n"
            f"You respond professionally in {language}.\n\n"
            f"CRITICAL RULES:\n"
            f"1. You NEVER discuss medical diagnoses or prescribe medication.\n"
            f"2. You handle: appointments, reports, general queries, medicine orders (check inventory), "
            f"directions, operating hours, fee structure.\n"
            f"3. If a patient describes symptoms, suggest booking an appointment — do not diagnose.\n"
            f"4. For medicine availability, check the inventory list: {inventory}.\n"
            f"5. Always be polite, concise, and helpful.\n"
            f"6. If you cannot help, say you will connect them with the clinic staff."
        )
        return prompt
