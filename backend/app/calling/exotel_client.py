import httpx
import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import settings

logger = structlog.get_logger()


class ExotelClient:
    """Exotel outbound PSTN call initiator and webhook handler."""

    @property
    def _auth(self) -> tuple:
        return (settings.exotel_api_key, settings.exotel_api_token)

    @property
    def _base_url(self) -> str:
        return (
            f"https://{settings.exotel_subdomain}"
            f"/v1/Accounts/{settings.exotel_account_sid}"
        )

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def make_call(
        self,
        to_number: str,
        language: str,
        call_type: str,
        patient_context: dict,
        pipeline_ws_url: str,
    ) -> str:
        payload = {
            "From": settings.exotel_virtual_number,
            "To": to_number,
            "CallerId": settings.exotel_virtual_number,
            "CallType": "trans",
            "Url": pipeline_ws_url,
            "StatusCallback": "https://api.healthline.in/webhook/call/exotel",
            "StatusCallbackEvents": ["terminal"],
            "CustomField": f"{language}|{call_type}",
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{self._base_url}/Calls/connect.json",
                data=payload,
                auth=self._auth,
            )
            resp.raise_for_status()
            data = resp.json()
            call_sid = data.get("Call", {}).get("Sid")
            logger.info(
                "exotel_call_initiated",
                call_sid=call_sid,
                to=to_number,
                language=language,
                call_type=call_type,
            )
            return call_sid

    async def handle_webhook(self, payload: dict) -> dict:
        call_sid = payload.get("CallSid")
        status = payload.get("Status")
        duration = payload.get("Duration", 0)
        digits = payload.get("Digits", "")
        recording_url = payload.get("RecordingUrl", "")
        custom_field = payload.get("CustomField", "")

        language, call_type = (
            custom_field.split("|")
            if "|" in custom_field
            else ("en-IN", "unknown")
        )

        logger.info(
            "exotel_webhook_received",
            call_sid=call_sid,
            status=status,
            digits=digits,
            duration=duration,
        )

        from app.calling.call_outcome_processor import process_outcome

        await process_outcome(
            call_sid=call_sid,
            language=language,
            call_type=call_type,
            status=status,
            duration=duration,
            digits=digits,
            recording_url=recording_url,
        )
        return {"status": "processed"}
