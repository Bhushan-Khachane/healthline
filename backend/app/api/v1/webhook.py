import asyncio
import json
from typing import Any, Dict, Optional

import redis.asyncio as redis
import structlog
from fastapi import APIRouter, BackgroundTasks, HTTPException, Request
from fastapi.responses import JSONResponse
from sqlalchemy import select

import app.agents.graph as graph_module
from app.agents.state import HealthLineState
from app.config import settings
from app.database import AsyncSessionLocal
from app.models.patient import Patient
from app.schemas.whatsapp import ParsedWhatsAppMessage
from app.services.waba_manager import waba_manager
from app.whatsapp.media_handler import media_handler
from app.whatsapp.voice_handler import voice_handler
from app.whatsapp.webhook_handler import (
    is_valid_message_object,
    parse_payload,
    verify_signature,
)

logger = structlog.get_logger()
router = APIRouter()

AGGREGATION_WAIT_SECONDS = 1.5
REDIS_DEBOUNCE_KEY_PREFIX = "healthline:debounce:"
REDIS_BUFFER_KEY_PREFIX = "healthline:buffer:"


def _get_redis_client() -> redis.Redis:
    return redis.from_url(settings.redis_url, decode_responses=True)


@router.get("/whatsapp")
async def verify_webhook(request: Request):
    mode = request.query_params.get("hub.mode")
    token = request.query_params.get("hub.verify_token")
    challenge = request.query_params.get("hub.challenge")

    if mode and token:
        if mode == "subscribe" and token == settings.whatsapp_verify_token:
            logger.info("webhook_verified")
            return int(challenge)
        else:
            raise HTTPException(status_code=403, detail="Verification failed")

    raise HTTPException(status_code=400, detail="Missing parameters")


@router.post("/whatsapp")
async def receive_webhook(request: Request, background_tasks: BackgroundTasks):
    body = await request.body()

    try:
        data = json.loads(body)
    except json.JSONDecodeError:
        logger.warning("invalid_json_body")
        return JSONResponse({"status": "error", "message": "Invalid JSON"}, status_code=400)

    # Ignore status updates
    if not is_valid_message_object(data):
        return JSONResponse({"status": "ok"}, status_code=200)

    # Parse the message
    parsed = parse_payload(data)
    if not parsed:
        return JSONResponse({"status": "ok"}, status_code=200)

    # Get phone_number_id for WABA resolution
    phone_number_id = parsed.phone_number_id
    if not phone_number_id:
        logger.warning("missing_phone_number_id_in_webhook")
        return JSONResponse({"status": "ok"}, status_code=200)

    # Verify signature (per-WABA secret)
    if settings.environment == "production":
        async with AsyncSessionLocal() as db:
            app_secret = await waba_manager.get_app_secret(db, phone_number_id)
            if app_secret and not verify_signature(request, body, app_secret):
                logger.warning("invalid_webhook_signature", phone_number_id=phone_number_id)
                raise HTTPException(status_code=403, detail="Invalid signature")

    # Always return 200 immediately to Meta
    background_tasks.add_task(_process_message_async, parsed)
    return JSONResponse({"status": "ok"}, status_code=200)


async def _process_message_async(parsed: ParsedWhatsAppMessage):
    """Process message with Redis-backed debouncing and aggregation."""
    sender = parsed.from_number
    phone_number_id = parsed.phone_number_id or ""

    redis_client = _get_redis_client()
    buffer_key = f"{REDIS_BUFFER_KEY_PREFIX}{sender}"
    debounce_key = f"{REDIS_DEBOUNCE_KEY_PREFIX}{sender}"

    try:
        # Add message to Redis buffer
        message_json = json.dumps(parsed.model_dump(), default=str)
        await redis_client.lpush(buffer_key, message_json)
        await redis_client.expire(buffer_key, 60)

        # Set debounce flag with TTL
        is_new = await redis_client.set(debounce_key, "1", nx=True, ex=int(AGGREGATION_WAIT_SECONDS) + 1)

        if not is_new:
            # Another task is already waiting for this sender
            await redis_client.close()
            return

        # Wait for aggregation window
        await asyncio.sleep(AGGREGATION_WAIT_SECONDS)

        # Pop all messages from buffer atomically
        messages_raw = await redis_client.lrange(buffer_key, 0, -1)
        if messages_raw:
            await redis_client.delete(buffer_key)
        await redis_client.delete(debounce_key)
        await redis_client.close()

        if not messages_raw:
            return

        # Parse buffered messages
        messages = []
        for raw in reversed(messages_raw):  # lpush reverses order
            try:
                msg_data = json.loads(raw)
                messages.append(ParsedWhatsAppMessage(**msg_data))
            except Exception:
                continue

        if not messages:
            return

        await _process_aggregated(messages, phone_number_id)

    except Exception as e:
        logger.error("process_message_async_error", sender=sender, error=str(e))
        try:
            await redis_client.close()
        except Exception:
            pass


async def _process_aggregated(messages: list, phone_number_id: str):
    """Process aggregated messages through the agent graph."""
    sender = messages[0].from_number
    latest_msg = messages[-1]

    async with AsyncSessionLocal() as db:
        # Resolve WABA and get client
        wa_client = await waba_manager.get_client(db, phone_number_id)

        # Resolve provider by phone_number_id
        provider = await waba_manager.resolve_provider(db, phone_number_id)
        provider_id = str(provider.id) if provider else None

        # Lookup patient by phone number
        patient = None
        try:
            stmt = select(Patient).where(
                Patient.phone == sender,
                Patient.is_deleted == False,
            )
            result = await db.execute(stmt)
            patient = result.scalar_one_or_none()
        except Exception as e:
            logger.warning("patient_lookup_failed", sender=sender, error=str(e))

        patient_id = str(patient.id) if patient else None
        if patient and not provider_id:
            provider_id = str(patient.provider_id) if patient.provider_id else None

        # Combine text messages
        texts = []
        media_ids = []
        locations = []
        for msg in messages:
            if msg.content:
                texts.append(msg.content)
            if msg.media_id:
                media_ids.append((msg.media_id, msg.media_type, msg.media_caption))
            if msg.latitude is not None:
                locations.append((msg.latitude, msg.longitude))

        combined_text = " ".join(texts) if texts else None

        logger.info(
            "processing_aggregated_messages",
            sender=sender,
            message_count=len(messages),
            provider_id=provider_id,
            patient_id=patient_id,
            combined_text_preview=combined_text[:100] if combined_text else None,
        )

        # Build state
        state: HealthLineState = {
            "patient_id": patient_id,
            "provider_id": provider_id,
            "phone_number": sender,
            "conversation_history": [],
            "current_intent": "unknown",
            "patient_health_wallet": {},
            "current_session_data": {},
            "language": patient.language.value if patient and patient.language else "en",
            "urgency_level": "routine",
            "requires_human": False,
            "pending_confirmation": None,
            "last_agent": None,
            "incoming_message": combined_text or latest_msg.content or "",
            "outgoing_message": None,
            "outgoing_message_type": "text",
            "outgoing_buttons": None,
            "outgoing_list": None,
            "media_id": latest_msg.media_id,
            "media_type": latest_msg.message_type,
            "media_caption": latest_msg.media_caption,
            "document_filename": latest_msg.document_filename,
            "latitude": latest_msg.latitude,
            "longitude": latest_msg.longitude,
            "button_id": latest_msg.button_id,
            "button_title": latest_msg.button_title,
            "list_id": latest_msg.list_id,
            "list_title": latest_msg.list_title,
            "error": None,
            "completed": False,
            "retry_count": 0,
        }

        # Handle voice transcription
        if latest_msg.message_type == "audio" and latest_msg.media_id:
            try:
                audio_data = await wa_client.download_media(latest_msg.media_id)
                transcription = await voice_handler.transcribe(audio_data)
                if transcription:
                    state["incoming_message"] = transcription
                    logger.info("voice_transcribed", sender=sender, text=transcription[:100])
            except Exception as e:
                logger.error("voice_transcription_failed", sender=sender, error=str(e))

        # Handle media storage
        if latest_msg.media_id and latest_msg.message_type in ("image", "document"):
            try:
                file_path = await media_handler.download_and_store(
                    latest_msg.media_id,
                    sender,
                    file_prefix=latest_msg.message_type,
                    wa_client=wa_client,
                )
                if file_path:
                    state["current_session_data"] = {
                        **state.get("current_session_data", {}),
                        "stored_media_path": file_path,
                    }
            except Exception as e:
                logger.error("media_storage_failed", sender=sender, error=str(e))

        # Run LangGraph
        try:
            result = await graph_module.compiled_graph.ainvoke(
                state,
                config={"configurable": {"thread_id": sender}},
            )

            # Send response using the same WABA
            await _send_response(sender, result, wa_client)

        except Exception as e:
            logger.error("graph_execution_failed", sender=sender, error=str(e))
            await wa_client.send_text(
                sender,
                "I'm sorry, something went wrong. Please try again or type 'help' for assistance.",
            )

        # Mark messages as read
        try:
            for msg in messages:
                if msg.message_id:
                    await wa_client.mark_as_read(msg.message_id)
        except Exception:
            pass


async def _send_response(to: str, state: HealthLineState, wa_client):
    message = state.get("outgoing_message")
    message_type = state.get("outgoing_message_type", "text")
    buttons = state.get("outgoing_buttons")
    list_msg = state.get("outgoing_list")

    if not message:
        return

    try:
        if message_type == "buttons" and buttons:
            await wa_client.send_buttons(
                to=to,
                body=message,
                buttons=buttons,
            )
        elif message_type == "list" and list_msg:
            await wa_client.send_list(
                to=to,
                header=list_msg.get("header", "HealthLine"),
                body=message,
                button_label=list_msg.get("button_label", "Select"),
                sections=list_msg.get("sections", []),
            )
        else:
            await wa_client.send_text(to=to, text=message)

        logger.info("response_sent", to=to, message_type=message_type, message_preview=message[:100])

    except Exception as e:
        logger.error("send_response_failed", to=to, error=str(e))
