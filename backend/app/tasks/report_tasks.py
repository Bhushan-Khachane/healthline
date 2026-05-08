import asyncio
from datetime import datetime
from typing import Any, Dict, Optional

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import AsyncSessionLocal
from app.models.lab_report import LabReport
from app.tasks.async_utils import run_async
from app.tasks.celery_app import celery_app
from app.whatsapp.client import create_healthline_main_client

logger = structlog.get_logger()


@celery_app.task(bind=True, max_retries=3)
def analyze_lab_report(self, report_id: str, minio_path: str):
    """Background task to analyze a lab report with OCR + LLM."""
    try:
        run_async(_analyze_lab_report_async(report_id, minio_path))
        logger.info("lab_report_analysis_completed", report_id=report_id)
    except Exception as exc:
        logger.error("lab_report_analysis_failed", report_id=report_id, error=str(exc))
        raise self.retry(exc=exc, countdown=60)


async def _analyze_lab_report_async(report_id: str, minio_path: str) -> None:
    """Async implementation of lab report analysis."""
    from app.services.report_service import report_service
    from app.whatsapp.media_handler import media_handler

    async with AsyncSessionLocal() as db:
        # 1. Get report from DB
        result = await db.execute(
            select(LabReport).where(LabReport.id == report_id)
        )
        report = result.scalar_one_or_none()
        if not report:
            logger.error("report_not_found", report_id=report_id)
            return

        # 2. Download from MinIO
        try:
            file_bytes = media_handler.minio_client.get_object(
                settings.minio_bucket_name, minio_path
            ).read()
        except Exception as e:
            logger.error("minio_download_failed", report_id=report_id, error=str(e))
            return

        # 3. Extract text (OCR)
        text = report.ocr_text or ""
        if not text and file_bytes:
            # Determine file type from minio_path
            if minio_path.endswith(".pdf"):
                text = await report_service.extract_text_from_pdf(file_bytes)
            else:
                text = await report_service.extract_text_from_image(file_bytes)

        if not text:
            logger.warning("no_text_extracted", report_id=report_id)
            return

        # 4. Analyze with LLM
        analysis = await report_service.analyze_report_with_llm(text)

        # 5. Generate summary
        summary = await report_service.generate_summary(analysis)

        # 6. Update DB
        report.ocr_text = text
        report.extracted_values = analysis.get("values", [])
        report.summary_text = summary
        report.ai_analysis = str(analysis)
        report.lab_name = analysis.get("lab_name")
        report.report_date = _parse_date(analysis.get("date"))

        await db.commit()
        logger.info("lab_report_db_updated", report_id=report_id)

        # 7. Send summary to patient via WhatsApp
        try:
            from app.models.patient import Patient
            patient_result = await db.execute(
                select(Patient).where(Patient.id == report.patient_id)
            )
            patient = patient_result.scalar_one_or_none()
            if patient and patient.phone:
                client = create_healthline_main_client()
                await client.send_text(
                    to=patient.phone,
                    text=f"📊 Your lab report analysis is ready!\n\n{summary[:1000]}\n\nView full details in your HealthLine dashboard.",
                )
                logger.info("lab_report_summary_sent", patient_id=str(patient.id))
        except Exception as e:
            logger.error("summary_send_failed", report_id=report_id, error=str(e))


def _parse_date(date_str: Any) -> Optional[datetime]:
    if not date_str:
        return None
    if isinstance(date_str, datetime):
        return date_str
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%m/%d/%Y"):
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue
    return None
