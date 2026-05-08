from typing import Any, Dict

import structlog

from app.agents.state import HealthLineState

logger = structlog.get_logger()


async def human_handoff_agent(state: HealthLineState) -> HealthLineState:
    language = state.get("language", "en")
    provider_id = state.get("provider_id")
    patient_id = state.get("patient_id")
    phone_number = state.get("phone_number")

    messages = {
        "en": (
            "👨‍⚕️ I'm connecting you to a human doctor/staff member. "
            "Please wait a moment while we find the best person to assist you.\n\n"
            "In the meantime, if this is an emergency, please call 108 immediately."
        ),
        "hi": (
            "👨‍⚕️ मैं आपको एक मानव डॉक्टर/स्टाफ सदस्य से जोड़ रहा हूँ। "
            "कृपया थोड़ी देर इंतज़ार करें।\n\n"
            "इस बीच, अगर यह आपातकालीन स्थिति है, तो कृपया तुरंत 108 पर कॉल करें।"
        ),
        "mr": (
            "👨‍⚕️ मी तुम्हाला एका मानवी डॉक्टर/कर्मचाऱ्याशी जोडत आहे. "
            "कृपया थोडा वेळ थांबा.\n\n"
            "तातडीची परिस्थिती असल्यास, कृपया त्वरित 108 वर कॉल करा."
        ),
        "ta": (
            "👨‍⚕️ நான் உங்களை ஒரு மனித மருத்துவர்/பணியாளருடன் இணைக்கிறேன். "
            "தயவுசெய்து சிறிது காத்திருங்கள்.\n\n"
            "அவசர நிலையில், உடனடியாக 108 ஐ அழைக்கவும்."
        ),
        "te": (
            "👨‍⚕️ నేను మీకు ఒక మానవ డాక్టర్/సిబ్బందితో కనెక్ట్ చేస్తున్నాను. "
            "దయచేసి కొద్దిసేపు వేచి ఉండండి.\n\n"
            "అత్యవసర పరిస్థితిలో, వెంటనే 108 కి కాల్ చేయండి."
        ),
        "kn": (
            "👨‍⚕️ ನಾನು ನಿಮ್ಮನ್ನು ಒಬ್ಬ ಮಾನವ ವೈದ್ಯ/ಸಿಬ್ಬಂದಿಯೊಂದಿಗೆ ಸಂಪರ್ಕಿಸುತ್ತಿದ್ದೇನೆ. "
            "ದಯವಿಟ್ಟು ಸ್ವಲ್ಪ ಸಮಯ ಕಾಯಿರಿ.\n\n"
            "ತುರ್ತು ಸ್ಥಿತಿಯಲ್ಲಿ, ತಕ್ಷಣ 108 ಗೆ ಕರೆ ಮಾಡಿ."
        ),
        "bn": (
            "👨‍⚕️ আমি আপনাকে একজন মানব ডাক্তার/কর্মচারীর সাথে যোগাচ্ছি। "
            "অনুগ্রহ করে একটু অপেক্ষা করুন।\n\n"
            "জরুরী অবস্থায়, দয়া করে তাৎক্ষণিকভাবে 108 এ কল করুন।"
        ),
        "hinglish": (
            "👨‍⚕️ Main aapko ek real doctor/staff se connect kar raha hoon. "
            "Thodi der wait kijiye.\n\n"
            "Agar emergency hai toh 108 pe call karein."
        ),
    }

    state["outgoing_message"] = messages.get(language, messages["en"])
    state["outgoing_message_type"] = "text"
    state["last_agent"] = "human_handoff_agent"
    state["requires_human"] = True
    state["completed"] = True

    logger.info(
        "human_handoff_requested",
        phone=phone_number,
        provider_id=provider_id,
        patient_id=patient_id,
        language=language,
    )

    return state
