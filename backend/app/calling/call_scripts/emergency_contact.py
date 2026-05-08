from typing import Any, Dict


def get_emergency_contact_script(language_code: str, ctx: Dict[str, Any]) -> str:
    name = ctx.get("name", "patient")
    eta = ctx.get("ambulance_eta_minutes", "few")
    location = ctx.get("location_description", "their location")

    scripts = {
        "hi-IN": (
            f"यह HealthLine emergency call है। {name} ने एक emergency trigger किया है। "
            f"Ambulance भेज दी गई है, ETA {eta} minutes। Location: {location}। "
            f"आपको WhatsApp पर live tracking link मिलेगा। धन्यवाद।"
        ),
        "en-IN": (
            f"This is a HealthLine emergency call. {name} has triggered an emergency. "
            f"An ambulance has been dispatched with an ETA of {eta} minutes. "
            f"Location: {location}. You will receive a live tracking link on WhatsApp. Thank you."
        ),
        "hinglish": (
            f"Ye HealthLine emergency call hai. {name} ne ek emergency trigger kiya hai. "
            f"Ambulance bhej di gayi hai, ETA {eta} minutes. Location: {location}. "
            f"Aapko WhatsApp par live tracking link milega. Shukriya."
        ),
    }
    return scripts.get(language_code, scripts["en-IN"])
