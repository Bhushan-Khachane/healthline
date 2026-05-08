import uuid
from datetime import datetime

from sqlalchemy import Boolean, Column, Date, DateTime, ForeignKey, JSON, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class LabReport(Base):
    __tablename__ = "lab_reports"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    provider_id = Column(
        UUID(as_uuid=True),
        ForeignKey("providers.id", ondelete="CASCADE"),
        nullable=False,
    )
    patient_id = Column(
        UUID(as_uuid=True),
        ForeignKey("patients.id", ondelete="CASCADE"),
        nullable=False,
    )

    report_type = Column(String(100), nullable=True)
    lab_name = Column(String(255), nullable=True)
    report_date = Column(Date, nullable=True)

    # Extracted values
    extracted_values = Column(JSON, default=list)
    summary_text = Column(Text, nullable=True)
    ai_analysis = Column(Text, nullable=True)

    # Media
    file_url = Column(String(500), nullable=True)
    minio_path = Column(String(500), nullable=True)
    ocr_text = Column(Text, nullable=True)

    # Sharing
    shared_with_provider = Column(Boolean, default=False)
    shared_with_provider_id = Column(UUID(as_uuid=True), nullable=True)
    shared_at = Column(DateTime, nullable=True)

    # Soft delete
    is_deleted = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    patient = relationship("Patient", back_populates="lab_reports")
