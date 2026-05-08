from typing import Any, Dict

from app.calling.language_profiles import LANGUAGE_PROFILES


def get_appointment_reminder_script(language_code: str, ctx: Dict[str, Any]) -> str:
    profile = LANGUAGE_PROFILES.get(language_code, LANGUAGE_PROFILES["en-IN"])
    name = ctx.get("name", "patient")
    doctor = ctx.get("doctor_name", "your doctor")
    time = ctx.get("appointment_time", "the scheduled time")
    clinic = ctx.get("clinic_name", "the clinic")

    scripts = {
        "hi-IN": (
            f"नमस्ते {name}, यह HealthLine से reminder call है। "
            f"आपकी appointment {doctor} के साथ {time} पर {clinic} में है। "
            f"कृपया 15 minutes पहले पहुंचें। "
            f"Confirm करने के लिए 1 दबाएं, cancel के लिए 2 दबाएं, reschedule के लिए 3 दबाएं।"
        ),
        "en-IN": (
            f"Hello {name}, this is HealthLine reminding you about your appointment "
            f"with {doctor} at {time} at {clinic}. Please arrive 15 minutes early. "
            f"Press 1 to confirm, 2 to cancel, 3 to reschedule."
        ),
        "hinglish": (
            f"Hello {name}, ye HealthLine se reminder call hai. "
            f"Aapki appointment {doctor} ke saath {time} par {clinic} mein hai. "
            f"Please 15 minutes pehle pahunchein. "
            f"Confirm karne ke liye 1 dabayein, cancel ke liye 2, reschedule ke liye 3."
        ),
    }
    return scripts.get(language_code, scripts["en-IN"])
