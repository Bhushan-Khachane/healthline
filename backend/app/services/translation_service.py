from typing import Optional

import structlog

from app.llm.client import llm_client

logger = structlog.get_logger()


class TranslationService:
    async def translate(self, text: str, target_language: str) -> str:
        if target_language == "en":
            return text

        language_names = {
            "hi": "Hindi",
            "mr": "Marathi",
            "ta": "Tamil",
            "te": "Telugu",
            "kn": "Kannada",
            "bn": "Bengali",
            "hinglish": "Hinglish (mix of Hindi and English)",
        }

        lang_name = language_names.get(target_language, target_language)

        prompt = f"""Translate the following text to {lang_name}. Preserve meaning and tone.

Text: {text}

Translation:"""

        try:
            response = await llm_client.fast(
                prompt=prompt,
                system_prompt="You are a professional translator specializing in Indian languages and medical terminology.",
                temperature=0.1,
            )
            return response.strip()
        except Exception as e:
            logger.error("translation_failed", error=str(e), target=target_language)
            return text

    async def detect_language(self, text: str) -> str:
        prompt = f"""Detect the language of this text. Respond with ONLY the ISO 639-1 code or 'hinglish' if it's a mix of Hindi and English.

Text: {text}

Language code:"""

        try:
            response = await llm_client.fast(
                prompt=prompt,
                system_prompt="You are a language detection expert. Respond with only the language code.",
                temperature=0.0,
            )
            code = response.strip().lower()
            valid_codes = {"en", "hi", "mr", "ta", "te", "kn", "bn", "hinglish"}
            return code if code in valid_codes else "en"
        except Exception as e:
            logger.error("language_detection_failed", error=str(e))
            return "en"


translation_service = TranslationService()
