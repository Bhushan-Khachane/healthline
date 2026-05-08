import json
from typing import Any, Dict, List
from uuid import UUID

import structlog
from langchain_core.messages import HumanMessage
from sqlalchemy import select

from app.agents.state import HealthLineState
from app.database import AsyncSessionLocal
from app.llm.client import llm_client
from app.models.medicine import MedicineCategory
from app.models.prescription import Prescription
from app.services.pharmacy_service import pharmacy_service

logger = structlog.get_logger()

PHARMACY_SYSTEM_PROMPT = """You are HealthLine's pharmacy assistant. Help patients with medicine orders, prescription uploads, and availability checks.

CRITICAL RULES:
- You NEVER prescribe medicines. You NEVER recommend dosages.
- For prescription uploads: acknowledge receipt and explain next steps (verification, order processing).
- For medicine orders: ask for medicine name, quantity, and delivery preference.
- For availability checks: ask for medicine name and location.
- Always mention that Schedule H drugs require a valid prescription.
- Suggest generic alternatives when possible with price savings.

Respond in the patient's preferred language."""


async def pharmacy_agent(state: HealthLineState) -> HealthLineState:
    incoming = state.get("incoming_message", "")
    language = state.get("language", "en")
    intent = state.get("current_intent", "medicine_order")
    history = state.get("conversation_history", [])
    session_data = state.get("current_session_data", {})
    provider_id = state.get("provider_id")
    patient_id = state.get("patient_id")
    button_id = state.get("button_id", "")

    context = []
    for msg in history[-5:]:
        if hasattr(msg, "content"):
            role = "Patient" if isinstance(msg, HumanMessage) else "HealthLine"
            context.append(f"{role}: {msg.content}")
    context_text = "\n".join(context) if context else "No prior conversation."
    entities = session_data.get("extracted_entities", {})

    # Handle prescription verification status polling
    if intent == "prescription_status" and patient_id:
        try:
            async with AsyncSessionLocal() as db:
                stmt = (
                    select(Prescription)
                    .where(
                        Prescription.patient_id == UUID(patient_id),
                        Prescription.is_deleted == False,
                    )
                    .order_by(Prescription.created_at.desc())
                )
                result = await db.execute(stmt)
                prescriptions = result.scalars().all()

                if prescriptions:
                    latest = prescriptions[0]
                    if latest.is_verified:
                        state["outgoing_message"] = (
                            "✅ Your prescription has been verified by our team.\n"
                            "You can now order the prescribed medicines."
                        )
                        state["outgoing_buttons"] = [
                            {"id": "order_medicines", "title": "🛒 Order Medicines"},
                            {"id": "check_generics", "title": "💊 Check Generics"},
                        ]
                    else:
                        state["outgoing_message"] = (
                            "⏳ Your prescription is still under verification.\n"
                            "Our team will notify you once it's verified (usually within 30 minutes)."
                        )
                    state["outgoing_message_type"] = "text"
                    state["last_agent"] = "pharmacy_agent"
                    state["completed"] = True
                    return state
                else:
                    state["outgoing_message"] = "We couldn't find any prescriptions for you."
                    state["outgoing_message_type"] = "text"
                    state["last_agent"] = "pharmacy_agent"
                    state["completed"] = True
                    return state
        except Exception as e:
            logger.error("prescription_status_check_failed", error=str(e))

    # Handle medicine availability check
    if intent == "medicine_availability" and provider_id:
        medicine_name = entities.get("medicine_name") or incoming
        try:
            async with AsyncSessionLocal() as db:
                medicines = await pharmacy_service.search_medicines(
                    db, query=medicine_name, provider_id=UUID(provider_id)
                )

                if medicines:
                    lines = [f"💊 Available medicines matching '{medicine_name}':\n"]
                    for m in medicines[:5]:
                        stock = "✅ In Stock" if m.stock_quantity > 0 else "❌ Out of Stock"
                        schedule = ""
                        if m.category == MedicineCategory.SCHEDULE_H:
                            schedule = " (Schedule H - Prescription Required)"
                        elif m.category == MedicineCategory.SCHEDULE_H1:
                            schedule = " (Schedule H1 - Prescription Required)"
                        lines.append(
                            f"• {m.name} ({m.generic_name or 'Generic'})\n"
                            f"  Price: ₹{m.selling_price or m.mrp:.0f} | {stock}{schedule}"
                        )

                    state["outgoing_message"] = "\n".join(lines)
                    state["outgoing_message_type"] = "text"
                    state["outgoing_buttons"] = [
                        {"id": "order_now", "title": "🛒 Order Now"},
                        {"id": "check_another", "title": "🔍 Check Another"},
                        {"id": "upload_prescription", "title": "📄 Upload Prescription"},
                    ]
                    state["current_session_data"] = {
                        **session_data,
                        "last_searched_medicines": [
                            {
                                "id": str(m.id),
                                "name": m.name,
                                "price": m.selling_price or m.mrp or 0.0,
                            }
                            for m in medicines[:5]
                        ],
                    }
                else:
                    state["outgoing_message"] = (
                        f"Sorry, '{medicine_name}' is not available right now. "
                        f"Would you like to check another medicine or upload a prescription?"
                    )
                    state["outgoing_message_type"] = "text"
                    state["outgoing_buttons"] = [
                        {"id": "check_another", "title": "🔍 Check Another"},
                        {"id": "upload_prescription", "title": "📄 Upload Prescription"},
                    ]

                state["last_agent"] = "pharmacy_agent"
                state["completed"] = True
                return state
        except Exception as e:
            logger.error("medicine_search_failed", error=str(e))

    # Handle medicine order flow
    if intent == "medicine_order" and provider_id and patient_id:
        order_medicines: List[Dict[str, Any]] = session_data.get("order_medicines", [])
        delivery_address = session_data.get("delivery_address") or entities.get("delivery_address")
        delivery_time_slot = session_data.get("delivery_time_slot") or entities.get("delivery_time_slot")

        # Build order list from entities or last search
        if not order_medicines:
            if entities.get("medicine_name"):
                medicine_name = entities.get("medicine_name")
                qty = entities.get("quantity", 1)
                try:
                    async with AsyncSessionLocal() as db:
                        meds = await pharmacy_service.search_medicines(
                            db, query=medicine_name, provider_id=UUID(provider_id)
                        )
                        if meds:
                            order_medicines.append({
                                "id": str(meds[0].id),
                                "name": meds[0].name,
                                "quantity": qty,
                                "price": meds[0].selling_price or meds[0].mrp or 0.0,
                            })
                except Exception as e:
                    logger.error("order_medicine_lookup_failed", error=str(e))
            elif button_id == "order_now" and session_data.get("last_searched_medicines"):
                for m in session_data["last_searched_medicines"]:
                    order_medicines.append({
                        "id": m["id"],
                        "name": m["name"],
                        "quantity": 1,
                        "price": m["price"],
                    })
            elif incoming:
                lines = [l.strip() for l in incoming.split("\n") if l.strip()]
                try:
                    async with AsyncSessionLocal() as db:
                        for line in lines:
                            parts = line.rsplit(" ", 1)
                            name = line
                            qty = 1
                            if len(parts) == 2 and parts[1].isdigit():
                                name = parts[0]
                                qty = int(parts[1])
                            meds = await pharmacy_service.search_medicines(
                                db, query=name, provider_id=UUID(provider_id)
                            )
                            if meds:
                                order_medicines.append({
                                    "id": str(meds[0].id),
                                    "name": meds[0].name,
                                    "quantity": qty,
                                    "price": meds[0].selling_price or meds[0].mrp or 0.0,
                                })
                except Exception as e:
                    logger.error("order_parsing_failed", error=str(e))

        if not order_medicines:
            state["outgoing_message"] = (
                "What medicines would you like to order? "
                "Please list them (e.g., Paracetamol 10, Crocin 5)."
            )
            state["outgoing_message_type"] = "text"
            state["current_session_data"] = {
                **session_data,
                "order_medicines": [],
            }
            state["last_agent"] = "pharmacy_agent"
            state["completed"] = True
            return state

        if not delivery_address:
            state["outgoing_message"] = "Please provide your delivery address."
            state["outgoing_message_type"] = "text"
            state["current_session_data"] = {
                **session_data,
                "order_medicines": order_medicines,
            }
            state["last_agent"] = "pharmacy_agent"
            state["completed"] = True
            return state

        slot_map = {
            "slot_morning": "Morning (9 AM – 12 PM)",
            "slot_afternoon": "Afternoon (12 PM – 4 PM)",
            "slot_evening": "Evening (4 PM – 8 PM)",
        }
        if button_id in slot_map:
            delivery_time_slot = slot_map[button_id]

        if not delivery_time_slot:
            state["outgoing_message"] = "Please select your preferred delivery time slot."
            state["outgoing_message_type"] = "text"
            state["outgoing_buttons"] = [
                {"id": "slot_morning", "title": "🌅 Morning (9 AM – 12 PM)"},
                {"id": "slot_afternoon", "title": "☀️ Afternoon (12 PM – 4 PM)"},
                {"id": "slot_evening", "title": "🌙 Evening (4 PM – 8 PM)"},
            ]
            state["current_session_data"] = {
                **session_data,
                "order_medicines": order_medicines,
                "delivery_address": delivery_address,
            }
            state["last_agent"] = "pharmacy_agent"
            state["completed"] = True
            return state

        # Show summary and ask for confirmation
        if button_id == "confirm_order" or any(
            w in (incoming or "").lower() for w in ["yes", "confirm", "place order"]
        ):
            try:
                async with AsyncSessionLocal() as db:
                    medicines_payload = [
                        {"medicine_id": UUID(m["id"]), "quantity": m["quantity"]}
                        for m in order_medicines
                    ]
                    result = await pharmacy_service.create_order(
                        db,
                        patient_id=UUID(patient_id),
                        medicines=medicines_payload,
                        pharmacy_id=UUID(provider_id),
                    )
                    if result.get("status") == "error":
                        state["outgoing_message"] = (
                            f"Sorry, we couldn't place your order: {result['message']}"
                        )
                    else:
                        state["outgoing_message"] = (
                            f"✅ Order placed successfully!\n"
                            f"Order ID: {result['order_id']}\n"
                            f"Total: ₹{result['total']:.0f}\n"
                            f"Items: {len(result['items'])}\n"
                            f"Delivery to: {delivery_address}\n"
                            f"Time slot: {delivery_time_slot}\n\n"
                            f"You'll receive updates as your order is processed."
                        )
                    state["outgoing_message_type"] = "text"
                    state["current_session_data"] = {
                        **session_data,
                        "order_medicines": [],
                        "delivery_address": None,
                        "delivery_time_slot": None,
                        "last_searched_medicines": None,
                    }
                    state["last_agent"] = "pharmacy_agent"
                    state["completed"] = True
                    return state
            except Exception as e:
                logger.error("order_creation_failed", error=str(e))
                state["outgoing_message"] = "Sorry, we couldn't place your order. Please try again."
                state["outgoing_message_type"] = "text"
                state["last_agent"] = "pharmacy_agent"
                state["completed"] = True
                return state
        elif button_id == "cancel_order" or any(
            w in (incoming or "").lower() for w in ["no", "cancel"]
        ):
            state["outgoing_message"] = "Order cancelled. Let me know if you need anything else."
            state["outgoing_message_type"] = "text"
            state["current_session_data"] = {
                **session_data,
                "order_medicines": [],
                "delivery_address": None,
                "delivery_time_slot": None,
            }
            state["last_agent"] = "pharmacy_agent"
            state["completed"] = True
            return state
        else:
            summary_lines = ["Please review your order:\n"]
            for m in order_medicines:
                line_total = m["price"] * m["quantity"]
                summary_lines.append(f"• {m['name']} x {m['quantity']} = ₹{line_total:.0f}")
            total = sum(m["price"] * m["quantity"] for m in order_medicines)
            summary_lines.append(f"\nTotal: ₹{total:.0f}")
            summary_lines.append(f"Address: {delivery_address}")
            summary_lines.append(f"Time slot: {delivery_time_slot}")
            state["outgoing_message"] = (
                "\n".join(summary_lines) + "\n\nWould you like to confirm this order?"
            )
            state["outgoing_message_type"] = "text"
            state["outgoing_buttons"] = [
                {"id": "confirm_order", "title": "✅ Confirm Order"},
                {"id": "add_more", "title": "➕ Add More"},
                {"id": "cancel_order", "title": "❌ Cancel"},
            ]
            state["current_session_data"] = {
                **session_data,
                "order_medicines": order_medicines,
                "delivery_address": delivery_address,
                "delivery_time_slot": delivery_time_slot,
            }
            state["last_agent"] = "pharmacy_agent"
            state["completed"] = True
            return state

    # Handle prescription upload acknowledgment
    if intent == "prescription_upload":
        stored_media = session_data.get("stored_media_path")
        if stored_media:
            state["outgoing_message"] = (
                "📄 Prescription received! Our team will verify it within 30 minutes.\n\n"
                "Once verified, you can:\n"
                "• Order the prescribed medicines\n"
                "• Check generic alternatives\n"
                "• Schedule a follow-up\n\n"
                "You'll receive a WhatsApp notification once verification is complete."
            )
            state["outgoing_message_type"] = "text"
            state["outgoing_buttons"] = [
                {"id": "order_medicines", "title": "🛒 Order Medicines"},
                {"id": "check_generics", "title": "💊 Check Generics"},
                {"id": "schedule_followup", "title": "📅 Schedule Follow-up"},
            ]
        else:
            state["outgoing_message"] = (
                "Please upload a clear photo of your prescription. "
                "Make sure the doctor's name, registration number, and medicines are visible."
            )
            state["outgoing_message_type"] = "text"

        state["last_agent"] = "pharmacy_agent"
        state["completed"] = True
        return state

    # Fallback to LLM
    prompt = f"""Conversation context:
{context_text}

Patient intent: {intent}
Extracted entities: {entities}
Provider ID: {provider_id}
Patient ID: {patient_id}

Current message: {incoming}

Help the patient with their pharmacy request. Ask for missing details if needed."""

    try:
        response = await llm_client.reason(
            prompt=prompt,
            system_prompt=PHARMACY_SYSTEM_PROMPT,
            temperature=0.3,
        )
        state["outgoing_message"] = response
        state["outgoing_message_type"] = "text"
        state["last_agent"] = "pharmacy_agent"
        state["completed"] = True

    except Exception as e:
        logger.error("pharmacy_agent_error", error=str(e))
        state["outgoing_message"] = (
            "I'm sorry, I couldn't process your pharmacy request right now. "
            "Please try again or visit your nearest pharmacy."
        )
        state["outgoing_message_type"] = "text"
        state["error"] = str(e)

    return state
