from typing import Dict, Optional

DTMF_ACTION_MAP: Dict[str, str] = {
    "1": "confirm",
    "2": "cancel",
    "3": "reschedule",
    "4": "speak_to_human",
    "5": "order_now",
    "6": "pay_now",
    "7": "directions",
    "8": "details",
    "9": "repeat",
    "0": "emergency_escalation",
    "*": "main_menu",
    "#": "end_call",
}


class DTMFHandler:
    """Parse DTMF keypresses into structured actions."""

    @staticmethod
    def parse(digits: str) -> list[str]:
        """Parse a string of DTMF digits into actions."""
        if not digits:
            return []
        actions = []
        for digit in digits:
            action = DTMF_ACTION_MAP.get(digit)
            if action:
                actions.append(action)
        return actions

    @staticmethod
    def get_prompt_for_action(action: str, language_code: str) -> Optional[str]:
        """Return a language-specific voice prompt for an action."""
        from app.calling.language_profiles import LANGUAGE_PROFILES

        profile = LANGUAGE_PROFILES.get(language_code, LANGUAGE_PROFILES["en-IN"])
        prompts = {
            "confirm": profile.get("confirm_key"),
            "cancel": profile.get("cancel_key"),
            "reschedule": profile.get("reschedule_key"),
            "repeat": profile.get("repeat_key"),
        }
        return prompts.get(action)
