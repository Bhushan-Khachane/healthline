import httpx
import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import settings

logger = structlog.get_logger()


class SarvamSTTService:
    """Sarvam Saarika v3 speech-to-text wrapper."""

    API_BASE = "https://api.sarvam.ai"

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def transcribe(self, audio_bytes: bytes, language_code: str) -> str:
        if not settings.sarvam_api_key or settings.sarvam_api_key in ("", "your_sarvam_api_key"):
            logger.warning("sarvam_stt_skipped_no_api_key", language_code=language_code)
            return ""

        headers = {"api-subscription-key": settings.sarvam_api_key}
        files = {"file": ("audio.wav", audio_bytes, "audio/wav")}
        data = {"language_code": language_code, "model": "saarika:v3"}

        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                f"{self.API_BASE}/speech-to-text",
                headers=headers,
                data=data,
                files=files,
            )
            resp.raise_for_status()
            result = resp.json()
            transcript = result.get("transcript", "")
            logger.info(
                "sarvam_stt_success",
                language_code=language_code,
                transcript_length=len(transcript),
            )
            return transcript
