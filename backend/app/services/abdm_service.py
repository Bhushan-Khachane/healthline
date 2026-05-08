from typing import Dict, Optional

import httpx
import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import settings

logger = structlog.get_logger()


class ABDMService:
    """
    ABDM Gateway API integration (sandbox first).
    Registers HealthLine as HIP/HIU under India's Ayushman Bharat Digital Mission.
    """

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def _get_gateway_token(self) -> str:
        """Authenticate with ABDM gateway and return JWT access token."""
        payload = {
            "clientId": settings.abdm_client_id,
            "clientSecret": settings.abdm_client_secret,
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{settings.abdm_gateway_url}/v1/auth/cert",
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()
            token = data.get("accessToken")
            if not token:
                raise ValueError("No accessToken in ABDM auth response")
            return token

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def verify_abha(self, abha_number: str) -> Dict:
        """Verify a patient's ABHA ID via ABDM search API."""
        if not settings.enable_abdm:
            logger.warning("abdm_disabled")
            return {"status": "disabled"}

        token = await self._get_gateway_token()
        headers = {"Authorization": f"Bearer {token}"}
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(
                f"{settings.abdm_gateway_url}/v1/search/byAbhaId",
                params={"abhaId": abha_number},
                headers=headers,
            )
            resp.raise_for_status()
            return resp.json()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def create_abha(
        self,
        patient_id: str,
        aadhaar_number: str,
        mobile: str,
    ) -> Dict:
        """Create a new ABHA ID for a patient using Aadhaar + mobile OTP flow."""
        if not settings.enable_abdm:
            return {"status": "disabled"}

        token = await self._get_gateway_token()
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

        # Step 1: Generate OTP
        otp_payload = {
            "aadhaar": aadhaar_number,
            "mobile": mobile,
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{settings.abdm_gateway_url}/v1/registration/aadhaar/generateOtp",
                json=otp_payload,
                headers=headers,
            )
            resp.raise_for_status()
            txn_id = resp.json().get("txnId")
            return {"status": "otp_sent", "txn_id": txn_id}

    async def confirm_abha_otp(self, txn_id: str, otp: str) -> Dict:
        """Confirm OTP and retrieve new ABHA ID."""
        if not settings.enable_abdm:
            return {"status": "disabled"}

        token = await self._get_gateway_token()
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        payload = {"txnId": txn_id, "otp": otp}

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{settings.abdm_gateway_url}/v1/registration/aadhaar/verifyOtp",
                json=payload,
                headers=headers,
            )
            resp.raise_for_status()
            data = resp.json()
            abha_id = data.get("healthIdNumber")
            return {"status": "created", "abha_id": abha_id}

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def link_health_records(
        self,
        patient_id: str,
        abha_id: str,
    ) -> Dict:
        """Link HealthLine records to patient's ABHA ID."""
        if not settings.enable_abdm:
            return {"status": "disabled"}

        token = await self._get_gateway_token()
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        payload = {
            "abhaNumber": abha_id,
            "hipId": settings.abdm_hip_id,
            "hiuId": settings.abdm_hiu_id,
            "patientReference": patient_id,
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{settings.abdm_gateway_url}/v0.5/links/link/init",
                json=payload,
                headers=headers,
            )
            resp.raise_for_status()
            return resp.json()


abdm_service = ABDMService()
