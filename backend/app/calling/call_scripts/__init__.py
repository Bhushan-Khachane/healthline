from typing import Any, Dict

from .appointment_reminder import get_appointment_reminder_script
from .emergency_contact import get_emergency_contact_script
from .medicine_refill import get_medicine_refill_script
from .no_show_recovery import get_no_show_recovery_script
from .order_confirmation import get_order_confirmation_script
from .payment_reminder import get_payment_reminder_script
from .post_consult_followup import get_post_consult_followup_script
from .report_ready import get_report_ready_script

SCRIPT_REGISTRY = {
    "appointment_reminder": get_appointment_reminder_script,
    "report_ready": get_report_ready_script,
    "medicine_refill": get_medicine_refill_script,
    "no_show_recovery": get_no_show_recovery_script,
    "post_consult_followup": get_post_consult_followup_script,
    "emergency_contact": get_emergency_contact_script,
    "order_confirmation": get_order_confirmation_script,
    "payment_reminder": get_payment_reminder_script,
}


def get_script(event_type: str, language_code: str, patient_context: Dict[str, Any]) -> str:
    """Load a language-specific call script for an event type."""
    generator = SCRIPT_REGISTRY.get(event_type)
    if not generator:
        return f"HealthLine notification call. Event: {event_type}."
    return generator(language_code, patient_context)
