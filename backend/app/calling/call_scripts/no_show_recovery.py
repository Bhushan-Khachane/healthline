from typing import Any, Dict


def get_no_show_recovery_script(language_code: str, ctx: Dict[str, Any]) -> str:
    name = ctx.get("name", "patient")
    doctor = ctx.get("doctor_name", "your doctor")

    scripts = {
        "hi-IN": (
            f"नमस्ते {name}, हमने देखा कि आप आज {doctor} की appointment पर नहीं आए। "
            f"सब ठीक है? reschedule करने के लिए 1 दबाएं, clinic से बात करने के लिए 2 दबाएं।"
        ),
        "en-IN": (
            f"Hello {name}, we noticed you missed your appointment with {doctor} today. "
            f"Is everything alright? Press 1 to reschedule, 2 to speak to the clinic."
        ),
        "hinglish": (
            f"Hello {name}, humne dekha ki aap aaj {doctor} ki appointment par nahi aaye. "
            f"Sab theek hai? Reschedule karne ke liye 1 dabayein, clinic se baat karne ke liye 2."
        ),
    }
    return scripts.get(language_code, scripts["en-IN"])
