from typing import Any, Dict, List, Optional


class WhatsAppTemplate:
    @staticmethod
    def welcome(language: str = "en") -> str:
        greetings = {
            "en": """🏥 Welcome to HealthLine!
India's first AI health assistant on WhatsApp.

I can help you with:
🗓️ Book doctor appointments
💊 Order medicines & check prescriptions
🧪 Upload & understand your lab reports
🚑 Emergency ambulance dispatch
👨‍⚕️ Video consultation with a doctor
💉 Vaccination & health records

What's your preferred language?""",
            "hi": """🏥 HealthLine में आपका स्वागत है!
WhatsApp पर भारत का पहला AI हेल्थ असिस्टेंट।

मैं आपकी मदद कर सकता हूँ:
🗓️ डॉक्टर अपॉइंटमेंट बुक करें
💊 दवाइयाँ ऑर्डर करें
🧪 लैब रिपोर्ट समझें
🚑 एम्बुलेंस बुलाएं
👨‍⚕️ डॉक्टर से बात करें
💉 वैक्सीनेशन रिकॉर्ड्स

आपकी पसंदीदा भाषा क्या है?""",
            "hinglish": """🏥 Welcome to HealthLine!
India's first AI health assistant on WhatsApp 😊

Main aapki help kar sakta hoon:
🗓️ Doctor appointment book karna
💊 Medicines order karna
🧪 Lab reports samajhna
🚑 Emergency ambulance
👨‍⚕️ Doctor se baat karna
💉 Vaccination records

Aapki preferred language kya hai?""",
        }
        return greetings.get(language, greetings["en"])

    @staticmethod
    def consent_request(language: str = "en") -> str:
        messages = {
            "en": """📋 Before we proceed, we need your consent to store and process your health data.

We will use your data for:
• Booking and managing appointments
• Storing prescriptions and lab reports
• Emergency assistance and ambulance dispatch
• Health reminders and coaching

Your data is encrypted and stored securely in India.

Do you consent?""",
            "hi": """📋 आगे बढ़ने से पहले, हमें आपकी सेहत डेटा स्टोर और प्रोसेस करने की अनुमति चाहिए।

हम आपके डेटा का उपयोग करेंगे:
• अपॉइंटमेंट बुक करने और मैनेज करने के लिए
• प्रिस्क्रिप्शन और लैब रिपोर्ट स्टोर करने के लिए
• आपातकालीन सहायता के लिए
• सेहत रिमाइंडर और कोचिंग के लिए

आपका डेटा एन्क्रिप्टेड है और सुरक्षित रूप से भारत में स्टोर किया गया है।

क्या आप सहमत हैं?""",
        }
        return messages.get(language, messages["en"])

    @staticmethod
    def emergency_alert_patient(eta: int, driver_name: str, vehicle_number: str, driver_phone: str) -> str:
        return f"""🚑 Ambulance dispatched!
Driver: {driver_name}
Vehicle: {vehicle_number}
ETA: ~{eta} minutes
📞 Driver contact: {driver_phone}

Stay calm. Help is on the way."""

    @staticmethod
    def emergency_alert_hospital(
        eta: int,
        blood_group: Optional[str],
        allergies: List[str],
        conditions: List[str],
        medications: List[str],
    ) -> str:
        return f"""🏥 INCOMING PATIENT ALERT
ETA: {eta} min
Blood: {blood_group or "Unknown"}
Allergies: {', '.join(allergies) if allergies else 'None known'}
Conditions: {', '.join(conditions) if conditions else 'None known'}
Meds: {', '.join(medications) if medications else 'None'}

Source: HealthLine Emergency Dispatch"""

    @staticmethod
    def report_summary(
        report_type: str,
        report_date: str,
        values: List[Dict[str, Any]],
        trends: Optional[Dict[str, Any]] = None,
    ) -> str:
        lines = [f"📊 Your {report_type} Summary ({report_date})"]
        for v in values:
            icon = "✅" if v.get("status") == "normal" else "⚠️"
            lines.append(f"{icon} {v['test_name']}: {v['value']} {v.get('unit', '')} ({v.get('status', 'unknown')})")

        if trends:
            lines.append("")
            lines.append("💡 Trends:")
            for test, trend in trends.items():
                direction = "✅" if trend.get("improved") else "⚠️"
                lines.append(f"{direction} {test}: {trend['from']} → {trend['to']}")

        lines.append("")
        lines.append("⚠️ Disclaimer: AI summary only. Please consult your doctor.")
        return "\n".join(lines)

    @staticmethod
    def main_menu(language: str = "en") -> str:
        menus = {
            "en": """What can I help you with today?

HEALTH SERVICES
🗓️ Book Appointment
💊 Medicines & Pharmacy
🧪 Lab Reports

EMERGENCY
🚑 Call Ambulance (SOS)
👨‍⚕️ Talk to Doctor Now

MY HEALTH
📂 My Health Wallet
💉 Vaccination Records
📊 My Health Trends

SUPPORT
🔄 Switch Language
👤 Manage Profile
❓ Help""",
        }
        return menus.get(language, menus["en"])
