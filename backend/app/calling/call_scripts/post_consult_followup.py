from typing import Any, Dict


def get_post_consult_followup_script(language_code: str, ctx: Dict[str, Any]) -> str:
    name = ctx.get("name", "patient")
    doctor = ctx.get("doctor_name", "your doctor")

    scripts = {
        "hi-IN": (
            f"नमस्ते {name}, {doctor} के साथ आपकी visit के 3 दिन हो गए। "
            f"आपकी recovery कैसी चल रही है? सब ठीक है तो 1 दबाएं, कुछ concern है तो 2 दबाएं, "
            f"doctor से baat करने के लिए 3 दबाएं।"
        ),
        "en-IN": (
            f"Hello {name}, it's been 3 days since your visit with {doctor}. "
            f"How is your recovery going? Press 1 if all is well, 2 if you have concerns, "
            f"3 to speak to the doctor."
        ),
        "hinglish": (
            f"Hello {name}, {doctor} ke saath aapki visit ke 3 din ho gaye. "
            f"Aapki recovery kaisi chal rahi hai? Sab theek hai toh 1 dabayein, "
            f"kuch concern hai toh 2, doctor se baat karne ke liye 3."
        ),
    }
    return scripts.get(language_code, scripts["en-IN"])
