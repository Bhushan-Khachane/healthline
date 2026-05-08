import uuid
from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, JSON, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id = Column(
        UUID(as_uuid=True),
        ForeignKey("patients.id", ondelete="CASCADE"),
        nullable=False,
    )
    provider_id = Column(
        UUID(as_uuid=True),
        ForeignKey("providers.id", ondelete="CASCADE"),
        nullable=False,
    )

    # Message details
    message_id = Column(String(100), nullable=True, index=True)
    direction = Column(String(10), nullable=False)  # inbound / outbound
    message_type = Column(String(20), nullable=False)  # text, image, audio, document, location, button, list
    content = Column(Text, nullable=True)
    media_url = Column(String(500), nullable=True)
    message_metadata = Column("metadata", JSON, default=dict)

    # LangGraph state snapshot
    intent = Column(String(50), nullable=True)
    urgency_level = Column(String(20), nullable=True)
    agent_name = Column(String(50), nullable=True)

    # Soft delete
    is_deleted = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    patient = relationship("Patient", back_populates="conversations")
