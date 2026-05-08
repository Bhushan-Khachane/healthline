import httpx
import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import settings

logger = structlog.get_logger()


class SarvamTTSService:
    """Sarvam Bulbul v3 text-to-speech wrapper."""

    API_BASE = "https://api.sarvam.ai"

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def synthesize(self, text: str, speaker: str, language_code: str) -> bytes:
        if not settings.sarvam_api_key or settings.sarvam_api_key in ("", "your_sarvam_api_key"):
            logger.warning("sarvam_tts_skipped_no_api_key", language_code=language_code, speaker=speaker)
            return b""

        headers = {
            "api-subscription-key": settings.sarvam_api_key,
            "Content-Type": "application/json",
        }
        payload = {
            "text": text,
            "target_language_code": language_code,
            "speaker": speaker,
            "model": "bulbul:v3",
            "pitch": 0,
            "pace": 1.0,
            "loudness": 1.0,
            "enable_preprocessing": True,
        }

        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                f"{self.API_BASE}/text-to-speech",
                headers=headers,
                json=payload,
            )
            resp.raise_for_status()
            audio_bytes = resp.content
            logger.info(
                "sarvam_tts_success",
                language_code=language_code,
                speaker=speaker,
                audio_bytes=len(audio_bytes),
            )
            return audio_bytes
