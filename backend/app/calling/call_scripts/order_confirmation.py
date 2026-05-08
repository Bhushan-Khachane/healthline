from typing import Any, Dict


def get_order_confirmation_script(language_code: str, ctx: Dict[str, Any]) -> str:
    name = ctx.get("name", "patient")
    pharmacy = ctx.get("pharmacy_name", "the pharmacy")
    total = ctx.get("order_total", "the order")

    scripts = {
        "hi-IN": (
            f"नमस्ते {name}, आपका order {pharmacy} से ready है। "
            f"Total amount: ₹{total}। Pickup करने के लिए 1 दबाएं, "
            f"delivery की request के लिए 2 दबाएं, repeat के लिए 9 दबाएं।"
        ),
        "en-IN": (
            f"Hello {name}, your order from {pharmacy} is ready for pickup. "
            f"Total amount: ₹{total}. Press 1 to confirm pickup, 2 to request delivery, "
            f"9 to repeat."
        ),
        "hinglish": (
            f"Hello {name}, aapka order {pharmacy} se ready hai. "
            f"Total amount: ₹{total}। Pickup karne ke liye 1 dabayein, "
            f"delivery ki request ke liye 2, repeat ke liye 9."
        ),
    }
    return scripts.get(language_code, scripts["en-IN"])
