#!/usr/bin/env python3
"""End-to-end WhatsApp flow simulator."""

import json
import sys
from unittest.mock import AsyncMock, patch

import httpx

BASE_URL = "http://localhost:8000"


def create_text_message_payload(phone: str, text: str) -> dict:
    return {
        "object": "whatsapp_business_account",
        "entry": [
            {
                "id": "12345",
                "changes": [
                    {
                        "value": {
                            "messaging_product": "whatsapp",
                            "metadata": {
                                "display_phone_number": "1234567890",
                                "phone_number_id": "12345",
                            },
                            "contacts": [
                                {
                                    "wa_id": phone,
                                    "profile": {"name": "Test User"},
                                }
                            ],
                            "messages": [
                                {
                                    "id": "msg_test",
                                    "from": phone,
                                    "timestamp": "1234567890",
                                    "type": "text",
                                    "text": {"body": text},
                                }
                            ],
                        },
                        "field": "messages",
                    }
                ],
            }
        ],
    }


async def test_webhook_verification():
    print("\n1. Testing webhook verification...")
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{BASE_URL}/webhook/whatsapp?hub.mode=subscribe&hub.verify_token=healthline_webhook_verify_token&hub.challenge=1234567890"
        )
        assert resp.status_code == 200
        assert resp.text == "1234567890"
        print("   ✅ Webhook verification passed")


async def test_text_message_routing():
    print("\n2. Testing text message routing...")
    payload = create_text_message_payload("919876543210", "I want to book a doctor appointment")

    with patch("app.whatsapp.client.WhatsAppClient.send_text", new_callable=AsyncMock) as mock_send:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{BASE_URL}/webhook/whatsapp",
                json=payload,
            )
            assert resp.status_code == 200
            assert resp.json()["status"] == "ok"
        print("   ✅ Text message accepted and routed")


async def test_emergency_message():
    print("\n3. Testing emergency SOS message...")
    payload = create_text_message_payload("919876543210", "SOS emergency ambulance needed")

    with patch("app.whatsapp.client.WhatsAppClient.send_text", new_callable=AsyncMock) as mock_send:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{BASE_URL}/webhook/whatsapp",
                json=payload,
            )
            assert resp.status_code == 200
        print("   ✅ Emergency message accepted and routed")


async def test_button_reply():
    print("\n4. Testing button reply...")
    payload = {
        "object": "whatsapp_business_account",
        "entry": [
            {
                "id": "12345",
                "changes": [
                    {
                        "value": {
                            "messaging_product": "whatsapp",
                            "metadata": {
                                "display_phone_number": "1234567890",
                                "phone_number_id": "12345",
                            },
                            "contacts": [
                                {
                                    "wa_id": "919876543210",
                                    "profile": {"name": "Test User"},
                                }
                            ],
                            "messages": [
                                {
                                    "id": "msg_test",
                                    "from": "919876543210",
                                    "timestamp": "1234567890",
                                    "type": "interactive",
                                    "interactive": {
                                        "type": "button_reply",
                                        "button_reply": {
                                            "id": "book_appointment",
                                            "title": "Book Appointment",
                                        },
                                    },
                                }
                            ],
                        },
                        "field": "messages",
                    }
                ],
            }
        ],
    }

    with patch("app.whatsapp.client.WhatsAppClient.send_text", new_callable=AsyncMock) as mock_send:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{BASE_URL}/webhook/whatsapp",
                json=payload,
            )
            assert resp.status_code == 200
        print("   ✅ Button reply accepted and routed")


async def run_all_tests():
    print("=" * 50)
    print("HealthLine E2E WhatsApp Flow Simulator")
    print("=" * 50)

    try:
        await test_webhook_verification()
        await test_text_message_routing()
        await test_emergency_message()
        await test_button_reply()

        print("\n" + "=" * 50)
        print("🎉 All E2E tests passed!")
        print("=" * 50)
        return 0

    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        return 1


if __name__ == "__main__":
    import asyncio
    sys.exit(asyncio.run(run_all_tests()))
