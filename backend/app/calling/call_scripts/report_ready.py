from typing import Any, Dict

from app.calling.language_profiles import LANGUAGE_PROFILES


def get_report_ready_script(language_code: str, ctx: Dict[str, Any]) -> str:
    profile = LANGUAGE_PROFILES.get(language_code, LANGUAGE_PROFILES["en-IN"])
    name = ctx.get("name", "patient")
    report_type = ctx.get("report_type", "lab report")

    scripts = {
        "hi-IN": (
            f"नमस्ते {name}, आपका {report_type} ready हो गया है। "
            f"आप इसे HealthLine WhatsApp chat में देख सकते हैं। "
            f"Koi sawaal ho toh 3 दबाएं, repeat करने के लिए 9 दबाएं।"
        ),
        "en-IN": (
            f"Hello {name}, your {report_type} is ready. "
            f"You can view it in your HealthLine WhatsApp chat. "
            f"Press 3 if you have questions, or 9 to repeat this message."
        ),
        "hinglish": (
            f"Hello {name}, aapka {report_type} ready ho gaya hai. "
            f"Aap isse HealthLine WhatsApp chat mein dekh sakte hain. "
            f"Koi sawaal ho toh 3 dabayein, repeat karne ke liye 9."
        ),
    }
    return scripts.get(language_code, scripts["en-IN"])
