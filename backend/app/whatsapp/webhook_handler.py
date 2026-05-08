import hashlib
import hmac
from typing import Any, Dict, List, Optional

import structlog
from fastapi import Request

from app.schemas.whatsapp import (
    ParsedWhatsAppMessage,
    WhatsAppWebhookPayload,
)

logger = structlog.get_logger()


def verify_signature(request: Request, body: bytes, app_secret: str) -> bool:
    signature = request.headers.get("X-Hub-Signature-256", "")
    if not signature.startswith("sha256="):
        return False
    expected = hmac.new(
        app_secret.encode("utf-8"),
        body,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(signature[7:], expected)


def parse_payload(body: Dict[str, Any]) -> Optional[ParsedWhatsAppMessage]:
    try:
        payload = WhatsAppWebhookPayload(**body)
    except Exception as e:
        logger.warning("invalid_webhook_payload", error=str(e))
        return None

    if not payload.entry:
        return None

    entry = payload.entry[0]
    if not entry.changes:
        return None

    change = entry.changes[0]
    value = change.value

    if not value.messages:
        return None

    message = value.messages[0]
    contact = value.contacts[0] if value.contacts else None

    from_number = message.from_
    message_id = message.id
    timestamp = message.timestamp
    msg_type = message.type

    # Extract phone_number_id from metadata for WABA routing
    phone_number_id = None
    if value.metadata:
        phone_number_id = value.metadata.phone_number_id

    parsed = ParsedWhatsAppMessage(
        from_number=from_number,
        message_id=message_id,
        timestamp=timestamp,
        message_type=msg_type,
        phone_number_id=phone_number_id,
    )

    if msg_type == "text" and message.text:
        parsed.content = message.text.body

    elif msg_type == "interactive" and message.interactive:
        if message.interactive.type == "button_reply" and message.interactive.button_reply:
            parsed.button_id = message.interactive.button_reply.id
            parsed.button_title = message.interactive.button_reply.title
            parsed.content = message.interactive.button_reply.title
        elif message.interactive.type == "list_reply" and message.interactive.list_reply:
            parsed.list_id = message.interactive.list_reply.id
            parsed.list_title = message.interactive.list_reply.title
            parsed.content = message.interactive.list_reply.title

    elif msg_type == "image" and message.image:
        parsed.media_id = message.image.id
        parsed.media_caption = message.image.caption

    elif msg_type == "audio" and message.audio:
        parsed.media_id = message.audio.id
        parsed.is_voice = message.audio.voice or False

    elif msg_type == "document" and message.document:
        parsed.media_id = message.document.id
        parsed.document_filename = message.document.filename
        parsed.media_caption = message.document.caption

    elif msg_type == "location" and message.location:
        parsed.latitude = message.location.latitude
        parsed.longitude = message.location.longitude
        parsed.location_name = message.location.name
        parsed.content = f"Location: {message.location.latitude}, {message.location.longitude}"

    elif msg_type == "button" and message.button:
        parsed.button_id = message.button.id
        parsed.button_title = message.button.title
        parsed.content = message.button.title

    if message.context:
        parsed.context_message_id = message.context.get("id")

    logger.info(
        "parsed_whatsapp_message",
        from_number=from_number,
        message_type=msg_type,
        phone_number_id=phone_number_id,
        content_preview=parsed.content[:50] if parsed.content else None,
    )

    return parsed


def is_valid_message_object(body: Dict[str, Any]) -> bool:
    try:
        entries = body.get("entry", [])
        if not entries:
            return False
        changes = entries[0].get("changes", [])
        if not changes:
            return False
        value = changes[0].get("value", {})
        return bool(value.get("messages"))
    except Exception:
        return False
