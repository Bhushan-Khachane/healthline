from datetime import datetime
from typing import Dict, List, Optional

import httpx
import structlog

from app.config import settings

logger = structlog.get_logger()


class EmailService:
    """
    SendGrid-powered email service for HealthLine.
    Templates are bilingual (English + regional language) and DPDP-compliant.
    """

    API_BASE = "https://api.sendgrid.com/v3"

    @property
    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {settings.sendgrid_api_key}",
            "Content-Type": "application/json",
        }

    async def send_email(
        self,
        to_email: str,
        to_name: str,
        subject: str,
        html_body: str,
        text_body: Optional[str] = None,
    ) -> bool:
        if not settings.sendgrid_api_key:
            logger.warning("sendgrid_not_configured")
            return False

        payload = {
            "personalizations": [
                {
                    "to": [{"email": to_email, "name": to_name}],
                }
            ],
            "from": {"email": settings.from_email, "name": settings.from_name},
            "subject": subject,
            "content": [
                {"type": "text/plain", "value": text_body or ""},
                {"type": "text/html", "value": html_body},
            ],
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                resp = await client.post(
                    f"{self.API_BASE}/mail/send",
                    headers=self._headers,
                    json=payload,
                )
                resp.raise_for_status()
                logger.info("email_sent", to=to_email, subject=subject)
                return True
            except Exception as e:
                logger.error("email_send_failed", to=to_email, error=str(e))
                return False

    async def send_template_email(
        self,
        to_email: str,
        to_name: str,
        template_name: str,
        language: str,
        variables: dict,
    ) -> bool:
        """Send a pre-defined template email with variable substitution."""
        templates = self._load_templates()
        key = f"{template_name}_{language}"
        template = templates.get(key) or templates.get(f"{template_name}_en")

        if not template:
            logger.warning("email_template_not_found", template=template_name, language=language)
            return False

        subject = template["subject"]
        html = template["html"]
        for var_name, var_value in variables.items():
            subject = subject.replace(f"{{{{{var_name}}}}}", str(var_value))
            html = html.replace(f"{{{{{var_name}}}}}", str(var_value))

        return await self.send_email(to_email, to_name, subject, html)

    def _load_templates(self) -> Dict[str, Dict[str, str]]:
        """In production, load from DB or file. For now, inline minimal templates."""
        return {
            "appointment_confirmation_en": {
                "subject": "Your HealthLine Appointment is Confirmed",
                "html": """
                <html><body style="font-family:sans-serif;max-width:600px;margin:auto;">
                <h2 style="color:#0ea5e9;">HealthLine</h2>
                <p>Hi {{name}},</p>
                <p>Your appointment with <strong>{{doctor_name}}</strong> is confirmed for <strong>{{appointment_time}}</strong> at <strong>{{clinic_name}}</strong>.</p>
                <p>Please arrive 15 minutes early.</p>
                <a href="{{whatsapp_link}}" style="background:#0ea5e9;color:#fff;padding:12px 24px;text-decoration:none;border-radius:6px;display:inline-block;">Open WhatsApp</a>
                <p style="font-size:12px;color:#666;margin-top:24px;">This is an automated message from HealthLine. <a href="{{unsubscribe_link}}">Unsubscribe</a></p>
                </body></html>
                """,
            },
            "welcome_patient_en": {
                "subject": "Welcome to HealthLine — Your Family's Health Memory",
                "html": """
                <html><body style="font-family:sans-serif;max-width:600px;margin:auto;">
                <h2 style="color:#0ea5e9;">Welcome to HealthLine!</h2>
                <p>Hi {{name}},</p>
                <p>You've just joined India's most trusted AI health assistant. Here's what you can do:</p>
                <ul>
                <li>Book appointments via WhatsApp</li>
                <li>Upload lab reports for AI analysis</li>
                <li>Get medicine reminders and refill alerts</li>
                <li>Emergency SOS with one tap</li>
                </ul>
                <a href="{{whatsapp_link}}" style="background:#0ea5e9;color:#fff;padding:12px 24px;text-decoration:none;border-radius:6px;display:inline-block;">Start on WhatsApp</a>
                </body></html>
                """,
            },
            "welcome_provider_en": {
                "subject": "Welcome to HealthLine — Your AI Clinic Assistant is Ready",
                "html": """
                <html><body style="font-family:sans-serif;max-width:600px;margin:auto;">
                <h2 style="color:#0ea5e9;">Welcome to HealthLine!</h2>
                <p>Hi {{name}},</p>
                <p>Your clinic is now live on HealthLine. Your AI assistant is answering patient queries 24/7.</p>
                <ul>
                <li>WhatsApp Business Account connected</li>
                <li>Appointment bookings automated</li>
                <li>Reports delivered directly to patients</li>
                </ul>
                <a href="{{dashboard_link}}" style="background:#0ea5e9;color:#fff;padding:12px 24px;text-decoration:none;border-radius:6px;display:inline-block;">Open Dashboard</a>
                </body></html>
                """,
            },
            "lab_report_summary_en": {
                "subject": "Your Lab Report Summary — HealthLine",
                "html": """
                <html><body style="font-family:sans-serif;max-width:600px;margin:auto;">
                <h2 style="color:#0ea5e9;">Lab Report Ready</h2>
                <p>Hi {{name}},</p>
                <p>Your <strong>{{report_type}}</strong> report from <strong>{{lab_name}}</strong> is ready.</p>
                <p><strong>AI Summary:</strong> {{summary}}</p>
                <a href="{{report_link}}" style="background:#0ea5e9;color:#fff;padding:12px 24px;text-decoration:none;border-radius:6px;display:inline-block;">View Full Report</a>
                <p style="font-size:12px;color:#666;margin-top:24px;">This is an automated message from HealthLine. <a href="{{unsubscribe_link}}">Unsubscribe</a></p>
                </body></html>
                """,
            },
            "monthly_health_summary_en": {
                "subject": "Your Monthly Health Summary — HealthLine",
                "html": """
                <html><body style="font-family:sans-serif;max-width:600px;margin:auto;">
                <h2 style="color:#0ea5e9;">Monthly Health Summary</h2>
                <p>Hi {{name}},</p>
                <p>Your health score for {{month}}: <strong>{{score}}/100</strong> ({{category}})</p>
                <p>Top recommendations:</p>
                <ul>{{recommendations}}</ul>
                <a href="{{whatsapp_link}}" style="background:#0ea5e9;color:#fff;padding:12px 24px;text-decoration:none;border-radius:6px;display:inline-block;">View in WhatsApp</a>
                </body></html>
                """,
            },
            "clinic_weekly_digest_en": {
                "subject": "Weekly Clinic Digest — HealthLine",
                "html": """
                <html><body style="font-family:sans-serif;max-width:600px;margin:auto;">
                <h2 style="color:#0ea5e9;">Weekly Digest</h2>
                <p>Hi {{name}},</p>
                <p>Here is your clinic performance summary for the week:</p>
                <ul>
                <li>Appointments: {{appointment_count}}</li>
                <li>Messages handled by AI: {{ai_messages}}</li>
                <li>Patient satisfaction: {{satisfaction}}</li>
                </ul>
                <a href="{{dashboard_link}}" style="background:#0ea5e9;color:#fff;padding:12px 24px;text-decoration:none;border-radius:6px;display:inline-block;">View Analytics</a>
                </body></html>
                """,
            },
            "prescription_record_en": {
                "subject": "Your Digital Prescription — HealthLine",
                "html": """
                <html><body style="font-family:sans-serif;max-width:600px;margin:auto;">
                <h2 style="color:#0ea5e9;">Digital Prescription</h2>
                <p>Hi {{name}},</p>
                <p>Your prescription from <strong>{{doctor_name}}</strong> is ready.</p>
                <p><strong>Medicines:</strong> {{medicines}}</p>
                <a href="{{prescription_link}}" style="background:#0ea5e9;color:#fff;padding:12px 24px;text-decoration:none;border-radius:6px;display:inline-block;">Download Prescription</a>
                </body></html>
                """,
            },
            "payment_receipt_en": {
                "subject": "Payment Receipt — HealthLine",
                "html": """
                <html><body style="font-family:sans-serif;max-width:600px;margin:auto;">
                <h2 style="color:#0ea5e9;">Payment Confirmed</h2>
                <p>Hi {{name}},</p>
                <p>We received your payment of <strong>₹{{amount}}</strong> for <strong>{{purpose}}</strong>.</p>
                <p>Transaction ID: {{transaction_id}}</p>
                <p>Date: {{date}}</p>
                <a href="{{whatsapp_link}}" style="background:#0ea5e9;color:#fff;padding:12px 24px;text-decoration:none;border-radius:6px;display:inline-block;">View in WhatsApp</a>
                </body></html>
                """,
            },
        }


email_service = EmailService()
