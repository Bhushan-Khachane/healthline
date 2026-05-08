from typing import Any, Dict

from app.calling.language_profiles import LANGUAGE_PROFILES


def get_medicine_refill_script(language_code: str, ctx: Dict[str, Any]) -> str:
    name = ctx.get("name", "patient")
    medicine = ctx.get("medicine_name", "your medication")
    days_left = ctx.get("days_left", 5)

    scripts = {
        "hi-IN": (
            f"नमस्ते {name}, आपकी {medicine} सिर्फ {days_left} दिनों में खत्म होने वाली है। "
            f" refill order करने के लिए 1 दबाएं, नहीं चाहिए तो 2 दबाएं, doctor से baat करने के लिए 3 दबाएं।"
        ),
        "en-IN": (
            f"Hello {name}, your {medicine} will run out in {days_left} days. "
            f"Press 1 to place a refill order, 2 if you don't need it, 3 to speak to your doctor."
        ),
        "hinglish": (
            f"Hello {name}, aapki {medicine} sirf {days_left} dinon mein khatam hone wali hai. "
            f"Refill order karne ke liye 1 dabayein, nahi chahiye toh 2, doctor se baat karne ke liye 3."
        ),
    }
    return scripts.get(language_code, scripts["en-IN"])
