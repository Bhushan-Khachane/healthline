import io
import os
import tempfile
from typing import Optional

import httpx
import structlog

from app.config import settings

logger = structlog.get_logger()

# Load whisper model once at module level (lazy load on first use)
_whisper_model = None


def get_whisper_model():
    global _whisper_model
    if _whisper_model is None:
        try:
            import whisper
        except ImportError:
            logger.error("openai_whisper_not_installed")
            return None
        logger.info("loading_whisper_model")
        _whisper_model = whisper.load_model("base")
    return _whisper_model


class VoiceHandler:
    def __init__(self):
        self.sarvam_api_key = settings.sarvam_api_key
        self.sarvam_url = "https://api.sarvam.ai/speech-to-text-translate"

    async def transcribe(self, audio_bytes: bytes, language: str = "auto") -> Optional[str]:
        # Try Sarvam first for Indic languages
        if self.sarvam_api_key and language in ("hi", "mr", "ta", "te", "kn", "bn", "auto"):
            try:
                result = await self._transcribe_sarvam(audio_bytes, language)
                if result:
                    return result
            except Exception as e:
                logger.warning("sarvam_transcription_failed", error=str(e))

        # Fallback to local Whisper
        try:
            return await self._transcribe_whisper(audio_bytes)
        except Exception as e:
            logger.error("whisper_transcription_failed", error=str(e))
            return None

    async def _transcribe_sarvam(self, audio_bytes: bytes, language: str) -> Optional[str]:
        payload = {
            "model": "saaras:v1",
            "language_code": language if language != "auto" else "auto",
            "with_diarization": False,
        }
        files = {
            "file": ("audio.ogg", io.BytesIO(audio_bytes), "audio/ogg"),
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                self.sarvam_url,
                data=payload,
                files=files,
                headers={"api-subscription-key": self.sarvam_api_key},
            )
            resp.raise_for_status()
            data = resp.json()
            transcript = data.get("transcript") or data.get("text")
            logger.info("sarvam_transcription_success", language=language, length=len(transcript) if transcript else 0)
            return transcript

    async def _transcribe_whisper(self, audio_bytes: bytes) -> Optional[str]:
        model = get_whisper_model()
        if model is None:
            return None
        with tempfile.NamedTemporaryFile(suffix=".ogg", delete=False) as tmp:
            tmp.write(audio_bytes)
            tmp_path = tmp.name
        try:
            result = model.transcribe(tmp_path, fp16=False)
            text = result.get("text", "").strip()
            logger.info("whisper_transcription_success", length=len(text))
            return text
        finally:
            os.unlink(tmp_path)


voice_handler = VoiceHandler()
