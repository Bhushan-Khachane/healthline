from typing import Any, Dict


def get_payment_reminder_script(language_code: str, ctx: Dict[str, Any]) -> str:
    name = ctx.get("name", "patient")
    amount = ctx.get("amount_due", "the due amount")
    service = ctx.get("service_name", "the service")

    scripts = {
        "hi-IN": (
            f"नमस्ते {name}, यह HealthLine payment reminder है। "
            f"आपका {service} का payment ₹{amount} अभी बाकी है। "
            f"Pay करने के लिए 1 दबाएं, payment link WhatsApp पर भेजी जाएगी। "
            f"Koi sawaal ho toh 3 दबाएं।"
        ),
        "en-IN": (
            f"Hello {name}, this is a HealthLine payment reminder. "
            f"Your payment of ₹{amount} for {service} is still pending. "
            f"Press 1 to pay now and a payment link will be sent on WhatsApp. "
            f"Press 3 if you have questions."
        ),
        "hinglish": (
            f"Hello {name}, ye HealthLine payment reminder hai. "
            f"Aapka {service} ka payment ₹{amount} abhi baaki hai. "
            f"Pay karne ke liye 1 dabayein, payment link WhatsApp par bheji jayegi. "
            f"Koi sawaal ho toh 3 dabayein."
        ),
    }
    return scripts.get(language_code, scripts["en-IN"])
