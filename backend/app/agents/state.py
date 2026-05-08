from typing import Any, Dict, List, Optional, TypedDict

from langchain_core.messages import BaseMessage


class HealthLineState(TypedDict):
    patient_id: Optional[str]
    provider_id: Optional[str]
    phone_number: Optional[str]

    conversation_history: List[BaseMessage]
    current_intent: str  # appointment_book, pharmacy, ambulance_sos, symptom_check, etc.
    patient_health_wallet: Dict[str, Any]
    current_session_data: Dict[str, Any]
    language: str  # hi, mr, ta, te, kn, bn, en, hinglish
    urgency_level: str  # routine, urgent, emergency
    requires_human: bool
    pending_confirmation: Optional[Dict[str, Any]]
    last_agent: Optional[str]

    # Input/output
    incoming_message: Optional[str]
    outgoing_message: Optional[str]
    outgoing_message_type: str  # text, buttons, list, image, document, template
    outgoing_buttons: Optional[List[Dict[str, str]]]
    outgoing_list: Optional[Dict[str, Any]]

    # Media
    media_id: Optional[str]
    media_type: Optional[str]  # image, audio, document
    media_caption: Optional[str]
    document_filename: Optional[str]

    # Location
    latitude: Optional[float]
    longitude: Optional[float]

    # Interactive selections
    button_id: Optional[str]
    button_title: Optional[str]
    list_id: Optional[str]
    list_title: Optional[str]

    # Flags
    error: Optional[str]
    completed: bool
    retry_count: int
