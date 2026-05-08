import asyncio
import json
from typing import Any, Dict, List, Optional

import httpx
import structlog
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.config import settings

logger = structlog.get_logger()

RATE_LIMIT_PER_SEC = 80
MIN_INTERVAL = 1.0 / RATE_LIMIT_PER_SEC


class WhatsAppClient:
    def __init__(self, phone_number_id: str, access_token: str):
        self.phone_number_id = phone_number_id
        self.access_token = access_token
        self.base_url = f"{settings.whatsapp_api_base}/{phone_number_id}"
        self.headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        }
        self._last_send_time = 0.0
        self._lock = asyncio.Lock()

    async def _rate_limited_request(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        async with self._lock:
            now = asyncio.get_event_loop().time()
            elapsed = now - self._last_send_time
            if elapsed < MIN_INTERVAL:
                await asyncio.sleep(MIN_INTERVAL - elapsed)
            self._last_send_time = asyncio.get_event_loop().time()

        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/messages",
                    headers=self.headers,
                    json=payload,
                )
                response.raise_for_status()
                return response.json()
            except httpx.HTTPStatusError as e:
                logger.error(
                    "whatsapp_api_error",
                    status_code=e.response.status_code,
                    response=e.response.text,
                    payload=payload,
                )
                raise

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type((httpx.HTTPStatusError, httpx.ConnectError)),
    )
    async def send_text(self, to: str, text: str) -> Dict[str, Any]:
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "text",
            "text": {"preview_url": False, "body": text[:4096]},
        }
        return await self._rate_limited_request(payload)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type((httpx.HTTPStatusError, httpx.ConnectError)),
    )
    async def send_buttons(
        self, to: str, body: str, buttons: List[Dict[str, str]], header: Optional[str] = None
    ) -> Dict[str, Any]:
        button_payloads = [
            {"type": "reply", "reply": {"id": btn["id"], "title": btn["title"]}}
            for btn in buttons[:3]
        ]
        payload: Dict[str, Any] = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "interactive",
            "interactive": {
                "type": "button",
                "body": {"text": body[:1024]},
                "action": {"buttons": button_payloads},
            },
        }
        if header:
            payload["interactive"]["header"] = {"type": "text", "text": header[:60]}
        return await self._rate_limited_request(payload)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type((httpx.HTTPStatusError, httpx.ConnectError)),
    )
    async def send_list(
        self,
        to: str,
        header: str,
        body: str,
        button_label: str,
        sections: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "interactive",
            "interactive": {
                "type": "list",
                "header": {"type": "text", "text": header[:60]},
                "body": {"text": body[:1024]},
                "action": {
                    "button": button_label[:20],
                    "sections": [
                        {
                            "title": sec["title"][:24],
                            "rows": [
                                {
                                    "id": row["id"][:200],
                                    "title": row["title"][:24],
                                    "description": row.get("description", "")[:72],
                                }
                                for row in sec["rows"]
                            ],
                        }
                        for sec in sections
                    ],
                },
            },
        }
        return await self._rate_limited_request(payload)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type((httpx.HTTPStatusError, httpx.ConnectError)),
    )
    async def send_image(self, to: str, image_url: str, caption: Optional[str] = None) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "image",
            "image": {"link": image_url},
        }
        if caption:
            payload["image"]["caption"] = caption[:1024]
        return await self._rate_limited_request(payload)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type((httpx.HTTPStatusError, httpx.ConnectError)),
    )
    async def send_document(
        self, to: str, document_url: str, filename: str, caption: Optional[str] = None
    ) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "document",
            "document": {"link": document_url, "filename": filename},
        }
        if caption:
            payload["document"]["caption"] = caption[:1024]
        return await self._rate_limited_request(payload)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type((httpx.HTTPStatusError, httpx.ConnectError)),
    )
    async def send_template(
        self,
        to: str,
        template_name: str,
        language_code: str = "en",
        components: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "template",
            "template": {
                "name": template_name,
                "language": {"code": language_code},
            },
        }
        if components:
            payload["template"]["components"] = components
        return await self._rate_limited_request(payload)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type((httpx.HTTPStatusError, httpx.ConnectError)),
    )
    async def send_location(
        self, to: str, latitude: float, longitude: float, name: Optional[str] = None, address: Optional[str] = None
    ) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "location",
            "location": {
                "latitude": latitude,
                "longitude": longitude,
            },
        }
        if name:
            payload["location"]["name"] = name[:100]
        if address:
            payload["location"]["address"] = address[:200]
        return await self._rate_limited_request(payload)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type((httpx.HTTPStatusError, httpx.ConnectError)),
    )
    async def mark_as_read(self, message_id: str) -> Dict[str, Any]:
        payload = {
            "messaging_product": "whatsapp",
            "status": "read",
            "message_id": message_id,
        }
        return await self._rate_limited_request(payload)

    async def download_media(self, media_id: str) -> bytes:
        url = f"{settings.whatsapp_api_base}/{media_id}"
        async with httpx.AsyncClient(timeout=30.0) as client:
            meta_resp = await client.get(url, headers=self.headers)
            meta_resp.raise_for_status()
            meta = meta_resp.json()
            download_url = meta.get("url")
            if not download_url:
                raise ValueError(f"No download URL for media {media_id}")
            data_resp = await client.get(download_url, headers=self.headers)
            data_resp.raise_for_status()
            return data_resp.content


def create_healthline_main_client() -> WhatsAppClient:
    return WhatsAppClient(
        phone_number_id=settings.healthline_main_phone_number_id,
        access_token=settings.healthline_main_waba_access_token,
    )
