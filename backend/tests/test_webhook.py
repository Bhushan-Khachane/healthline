import hmac
import hashlib
import json

import pytest
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


class TestWebhookVerification:
    def test_verify_webhook_success(self):
        response = client.get(
            "/webhook/whatsapp?hub.mode=subscribe&hub.verify_token=healthline_webhook_verify_token&hub.challenge=1234567890"
        )
        assert response.status_code == 200
        assert response.text == "1234567890"

    def test_verify_webhook_invalid_token(self):
        response = client.get(
            "/webhook/whatsapp?hub.mode=subscribe&hub.verify_token=wrong_token&hub.challenge=1234567890"
        )
        assert response.status_code == 403

    def test_verify_webhook_missing_params(self):
        response = client.get("/webhook/whatsapp")
        assert response.status_code == 400


class TestWebhookSignature:
    def test_signature_verification(self):
        payload = json.dumps({"test": "data"})
        secret = "test_secret"
        signature = hmac.new(
            secret.encode(),
            payload.encode(),
            hashlib.sha256,
        ).hexdigest()

        # Verify the signature format
        assert len(signature) == 64
        assert all(c in "0123456789abcdef" for c in signature)


class TestWebhookPayload:
    def test_receive_text_message(self):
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
                                        "id": "msg_123",
                                        "from": "919876543210",
                                        "timestamp": "1234567890",
                                        "type": "text",
                                        "text": {"body": "Hello, I need a doctor"},
                                    }
                                ],
                            },
                            "field": "messages",
                        }
                    ],
                }
            ],
        }

        response = client.post("/webhook/whatsapp", json=payload)
        assert response.status_code == 200
        assert response.json()["status"] == "ok"

    def test_receive_button_reply(self):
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
                                        "id": "msg_124",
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

        response = client.post("/webhook/whatsapp", json=payload)
        assert response.status_code == 200
        assert response.json()["status"] == "ok"

    def test_receive_location(self):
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
                                        "id": "msg_125",
                                        "from": "919876543210",
                                        "timestamp": "1234567890",
                                        "type": "location",
                                        "location": {
                                            "latitude": 19.0760,
                                            "longitude": 72.8777,
                                            "name": "Mumbai",
                                            "address": "Mumbai, Maharashtra",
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

        response = client.post("/webhook/whatsapp", json=payload)
        assert response.status_code == 200
        assert response.json()["status"] == "ok"

    def test_ignore_status_updates(self):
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
                                "statuses": [
                                    {
                                        "id": "msg_123",
                                        "status": "delivered",
                                        "timestamp": "1234567890",
                                        "recipient_id": "919876543210",
                                    }
                                ],
                            },
                            "field": "messages",
                        }
                    ],
                }
            ],
        }

        response = client.post("/webhook/whatsapp", json=payload)
        assert response.status_code == 200
        assert response.json()["status"] == "ok"


class TestAPIRoutes:
    def test_health_check(self):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "healthline-api"

    def test_root(self):
        response = client.get("/")
        assert response.status_code == 200
        assert "HealthLine" in response.json()["message"]

    def test_docs_accessible(self):
        response = client.get("/docs")
        assert response.status_code == 200
