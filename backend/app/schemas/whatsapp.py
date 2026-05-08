from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class WhatsAppContact(BaseModel):
    wa_id: str
    profile: Optional[Dict[str, Any]] = None


class WhatsAppText(BaseModel):
    body: str


class WhatsAppButtonReply(BaseModel):
    id: str
    title: str


class WhatsAppListReply(BaseModel):
    id: str
    title: str
    description: Optional[str] = None


class WhatsAppInteractive(BaseModel):
    type: str
    button_reply: Optional[WhatsAppButtonReply] = None
    list_reply: Optional[WhatsAppListReply] = None


class WhatsAppImage(BaseModel):
    id: str
    mime_type: Optional[str] = None
    sha256: Optional[str] = None
    caption: Optional[str] = None


class WhatsAppAudio(BaseModel):
    id: str
    mime_type: Optional[str] = None
    sha256: Optional[str] = None
    voice: Optional[bool] = None


class WhatsAppDocument(BaseModel):
    id: str
    mime_type: Optional[str] = None
    sha256: Optional[str] = None
    filename: Optional[str] = None
    caption: Optional[str] = None


class WhatsAppLocation(BaseModel):
    latitude: float
    longitude: float
    name: Optional[str] = None
    address: Optional[str] = None


class WhatsAppMessage(BaseModel):
    id: str
    from_: str = Field(..., alias="from")
    timestamp: str
    type: str
    text: Optional[WhatsAppText] = None
    interactive: Optional[WhatsAppInteractive] = None
    image: Optional[WhatsAppImage] = None
    audio: Optional[WhatsAppAudio] = None
    document: Optional[WhatsAppDocument] = None
    location: Optional[WhatsAppLocation] = None
    button: Optional[WhatsAppButtonReply] = None
    context: Optional[Dict[str, Any]] = None

    class Config:
        populate_by_name = True


class WhatsAppStatus(BaseModel):
    id: str
    status: str
    timestamp: str
    recipient_id: str
    conversation: Optional[Dict[str, Any]] = None


class WhatsAppMetadata(BaseModel):
    display_phone_number: str
    phone_number_id: str


class WhatsAppValue(BaseModel):
    messaging_product: str
    metadata: WhatsAppMetadata
    contacts: Optional[List[WhatsAppContact]] = None
    messages: Optional[List[WhatsAppMessage]] = None
    statuses: Optional[List[WhatsAppStatus]] = None


class WhatsAppChange(BaseModel):
    value: WhatsAppValue
    field: str


class WhatsAppEntry(BaseModel):
    id: str
    changes: List[WhatsAppChange]


class WhatsAppWebhookPayload(BaseModel):
    object: str
    entry: List[WhatsAppEntry]


class ParsedWhatsAppMessage(BaseModel):
    from_number: str
    message_id: str
    timestamp: str
    message_type: str
    content: Optional[str] = None
    media_id: Optional[str] = None
    media_caption: Optional[str] = None
    button_id: Optional[str] = None
    button_title: Optional[str] = None
    list_id: Optional[str] = None
    list_title: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    location_name: Optional[str] = None
    document_filename: Optional[str] = None
    is_voice: bool = False
    context_message_id: Optional[str] = None
    phone_number_id: Optional[str] = None
