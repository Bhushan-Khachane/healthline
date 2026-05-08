import io
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models.lab_report import LabReport
from app.services.report_service import report_service
from app.tasks.report_tasks import analyze_lab_report
from app.whatsapp.media_handler import media_handler
from sqlalchemy import select

router = APIRouter()


@router.post("/upload")
async def upload_report(
    patient_id: UUID,
    report_type: str,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    # Read file bytes
    file_bytes = await file.read()
    object_name = f"reports/{patient_id}/{file.filename}"

    # Store in MinIO
    media_handler.minio_client.put_object(
        settings.minio_bucket_name,
        object_name,
        io.BytesIO(file_bytes),
        length=len(file_bytes),
        content_type=file.content_type or "application/octet-stream",
    )

    # Extract text based on file type
    text = ""
    if file.content_type and "pdf" in file.content_type:
        text = await report_service.extract_text_from_pdf(file_bytes)
    elif file.content_type and "image" in file.content_type:
        text = await report_service.extract_text_from_image(file_bytes)

    # Create DB record
    report = LabReport(
        patient_id=patient_id,
        provider_id=None,  # Will be set later
        report_type=report_type,
        minio_path=object_name,
        ocr_text=text,
    )
    db.add(report)
    await db.commit()
    await db.refresh(report)

    # Trigger async analysis
    analyze_lab_report.delay(
        report_id=str(report.id),
        minio_path=object_name,
    )

    return {
        "report_id": str(report.id),
        "status": "processing",
        "message": "Report uploaded and is being analyzed. You'll receive a notification when complete.",
    }


@router.get("/{report_id}/analysis")
async def get_report_analysis(report_id: UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(LabReport).where(LabReport.id == report_id, LabReport.is_deleted == False)
    )
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    return {
        "report_id": str(report.id),
        "report_type": report.report_type,
        "report_date": report.report_date,
        "lab_name": report.lab_name,
        "extracted_values": report.extracted_values,
        "summary_text": report.summary_text,
        "ai_analysis": report.ai_analysis,
        "shared_with_provider": report.shared_with_provider,
    }
