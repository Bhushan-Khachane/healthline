"""Initial schema

Revision ID: 001
Revises:
Create Date: 2024-01-01 00:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create pgvector extension
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    # providers
    op.create_table(
        "providers",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("provider_type", sa.Enum("clinic", "hospital", "pharmacy", "ambulance", "diagnostic", "multi", name="provider_type"), nullable=False),
        sa.Column("legal_name", sa.String(255), nullable=True),
        sa.Column("gstin", sa.String(15), nullable=True, index=True),
        sa.Column("mci_registration", sa.String(50), nullable=True),
        sa.Column("phone", sa.String(20), nullable=False, index=True),
        sa.Column("email", sa.String(255), nullable=True),
        sa.Column("website", sa.String(255), nullable=True),
        sa.Column("address_line1", sa.String(255), nullable=True),
        sa.Column("address_line2", sa.String(255), nullable=True),
        sa.Column("city", sa.String(100), nullable=False, index=True),
        sa.Column("state", sa.String(100), nullable=False),
        sa.Column("pincode", sa.String(10), nullable=False),
        sa.Column("country", sa.String(50), default="India"),
        sa.Column("latitude", sa.Float, nullable=True),
        sa.Column("longitude", sa.Float, nullable=True),
        sa.Column("whatsapp_business_account_id", sa.String(50), nullable=True),
        sa.Column("whatsapp_phone_number_id", sa.String(50), nullable=True),
        sa.Column("whatsapp_number", sa.String(20), nullable=True),
        sa.Column("whatsapp_verified", sa.Boolean, default=False),
        sa.Column("hms_type", sa.String(50), default="healthline_native"),
        sa.Column("hms_config", sa.JSON, default=dict),
        sa.Column("subscription_tier", sa.Enum("free", "growth", "scale", "enterprise", name="subscription_tier"), default="free"),
        sa.Column("subscription_expires_at", sa.DateTime, nullable=True),
        sa.Column("is_active", sa.Boolean, default=True),
        sa.Column("is_verified", sa.Boolean, default=False),
        sa.Column("messages_sent_monthly", sa.Integer, default=0),
        sa.Column("ai_calls_monthly", sa.Integer, default=0),
        sa.Column("storage_used_mb", sa.Float, default=0.0),
        sa.Column("is_deleted", sa.Boolean, default=False),
        sa.Column("created_at", sa.DateTime, default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, default=sa.func.now(), onupdate=sa.func.now()),
    )

    # patients
    op.create_table(
        "patients",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("provider_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("providers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("phone", sa.String(20), nullable=False, index=True),
        sa.Column("name", sa.String(255), nullable=True),
        sa.Column("email", sa.String(255), nullable=True),
        sa.Column("date_of_birth", sa.Date, nullable=True),
        sa.Column("gender", sa.Enum("male", "female", "other", "prefer_not_to_say", name="gender"), nullable=True),
        sa.Column("blood_group", sa.Enum("A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-", name="blood_group"), nullable=True),
        sa.Column("language", sa.Enum("en", "hi", "mr", "ta", "te", "kn", "bn", "hinglish", name="language"), default="en"),
        sa.Column("height_cm", sa.Float, nullable=True),
        sa.Column("weight_kg", sa.Float, nullable=True),
        sa.Column("allergies", sa.JSON, default=list),
        sa.Column("chronic_conditions", sa.JSON, default=list),
        sa.Column("current_medications", sa.JSON, default=list),
        sa.Column("emergency_contacts", sa.JSON, default=list),
        sa.Column("address", sa.Text, nullable=True),
        sa.Column("city", sa.String(100), nullable=True),
        sa.Column("state", sa.String(100), nullable=True),
        sa.Column("pincode", sa.String(10), nullable=True),
        sa.Column("latitude", sa.Float, nullable=True),
        sa.Column("longitude", sa.Float, nullable=True),
        sa.Column("health_wallet_data", sa.JSON, default=dict),
        sa.Column("health_wallet_embedding", Vector(768), nullable=True),
        sa.Column("is_pro", sa.Boolean, default=False),
        sa.Column("pro_expires_at", sa.DateTime, nullable=True),
        sa.Column("family_members", sa.JSON, default=list),
        sa.Column("consent_granted", sa.Boolean, default=False),
        sa.Column("consent_granted_at", sa.DateTime, nullable=True),
        sa.Column("is_deleted", sa.Boolean, default=False),
        sa.Column("created_at", sa.DateTime, default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, default=sa.func.now(), onupdate=sa.func.now()),
    )

    # appointments
    op.create_table(
        "appointments",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("provider_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("providers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("patient_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("patients.id", ondelete="CASCADE"), nullable=False),
        sa.Column("doctor_name", sa.String(255), nullable=True),
        sa.Column("specialty", sa.String(100), nullable=True),
        sa.Column("scheduled_at", sa.DateTime, nullable=False),
        sa.Column("duration_minutes", sa.Integer, default=30),
        sa.Column("status", sa.Enum("pending", "confirmed", "checked_in", "in_progress", "completed", "cancelled", "no_show", "rescheduled", name="appointment_status"), default="pending"),
        sa.Column("appointment_type", sa.Enum("in_person", "telemedicine", "home_visit", name="appointment_type"), default="in_person"),
        sa.Column("fee", sa.Float, nullable=True),
        sa.Column("queue_number", sa.Integer, nullable=True),
        sa.Column("checked_in_at", sa.DateTime, nullable=True),
        sa.Column("started_at", sa.DateTime, nullable=True),
        sa.Column("completed_at", sa.DateTime, nullable=True),
        sa.Column("patient_notes", sa.Text, nullable=True),
        sa.Column("doctor_notes", sa.Text, nullable=True),
        sa.Column("symptoms", sa.Text, nullable=True),
        sa.Column("external_hms_id", sa.String(100), nullable=True),
        sa.Column("reminder_24h_sent", sa.Boolean, default=False),
        sa.Column("reminder_2h_sent", sa.Boolean, default=False),
        sa.Column("no_show_nudge_sent", sa.Boolean, default=False),
        sa.Column("is_deleted", sa.Boolean, default=False),
        sa.Column("created_at", sa.DateTime, default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, default=sa.func.now(), onupdate=sa.func.now()),
    )

    # prescriptions
    op.create_table(
        "prescriptions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("provider_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("providers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("patient_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("patients.id", ondelete="CASCADE"), nullable=False),
        sa.Column("doctor_name", sa.String(255), nullable=True),
        sa.Column("doctor_nmc_number", sa.String(50), nullable=True),
        sa.Column("prescription_date", sa.Date, nullable=True),
        sa.Column("diagnosis", sa.Text, nullable=True),
        sa.Column("instructions", sa.Text, nullable=True),
        sa.Column("medicines", sa.JSON, default=list),
        sa.Column("image_url", sa.String(500), nullable=True),
        sa.Column("minio_path", sa.String(500), nullable=True),
        sa.Column("ocr_text", sa.Text, nullable=True),
        sa.Column("is_verified", sa.Boolean, default=False),
        sa.Column("verified_by", sa.String(255), nullable=True),
        sa.Column("is_deleted", sa.Boolean, default=False),
        sa.Column("created_at", sa.DateTime, default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, default=sa.func.now(), onupdate=sa.func.now()),
    )

    # lab_reports
    op.create_table(
        "lab_reports",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("provider_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("providers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("patient_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("patients.id", ondelete="CASCADE"), nullable=False),
        sa.Column("report_type", sa.String(100), nullable=True),
        sa.Column("lab_name", sa.String(255), nullable=True),
        sa.Column("report_date", sa.Date, nullable=True),
        sa.Column("extracted_values", sa.JSON, default=list),
        sa.Column("summary_text", sa.Text, nullable=True),
        sa.Column("ai_analysis", sa.Text, nullable=True),
        sa.Column("file_url", sa.String(500), nullable=True),
        sa.Column("minio_path", sa.String(500), nullable=True),
        sa.Column("ocr_text", sa.Text, nullable=True),
        sa.Column("shared_with_provider", sa.Boolean, default=False),
        sa.Column("shared_with_provider_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("shared_at", sa.DateTime, nullable=True),
        sa.Column("is_deleted", sa.Boolean, default=False),
        sa.Column("created_at", sa.DateTime, default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, default=sa.func.now(), onupdate=sa.func.now()),
    )

    # medicines
    op.create_table(
        "medicines",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("provider_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("providers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("generic_name", sa.String(255), nullable=True),
        sa.Column("brand_name", sa.String(255), nullable=True),
        sa.Column("manufacturer", sa.String(255), nullable=True),
        sa.Column("category", sa.Enum("otc", "schedule_h", "schedule_h1", "prescription", name="medicine_category"), default="otc"),
        sa.Column("composition", sa.Text, nullable=True),
        sa.Column("form", sa.String(50), nullable=True),
        sa.Column("strength", sa.String(50), nullable=True),
        sa.Column("pack_size", sa.String(50), nullable=True),
        sa.Column("mrp", sa.Float, nullable=True),
        sa.Column("selling_price", sa.Float, nullable=True),
        sa.Column("stock_quantity", sa.Integer, default=0),
        sa.Column("is_available", sa.Boolean, default=True),
        sa.Column("last_synced_at", sa.DateTime, nullable=True),
        sa.Column("external_ids", sa.JSON, default=dict),
        sa.Column("is_deleted", sa.Boolean, default=False),
        sa.Column("created_at", sa.DateTime, default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, default=sa.func.now(), onupdate=sa.func.now()),
    )

    # ambulances
    op.create_table(
        "ambulances",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("provider_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("providers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("vehicle_number", sa.String(20), nullable=False, index=True),
        sa.Column("vehicle_type", sa.Enum("basic", "advanced", "icu", "neonatal", "mortuary", name="ambulance_type"), default="basic"),
        sa.Column("status", sa.Enum("available", "dispatched", "en_route", "on_scene", "transporting", "at_hospital", "off_duty", "maintenance", name="ambulance_status"), default="available"),
        sa.Column("driver_name", sa.String(255), nullable=True),
        sa.Column("driver_phone", sa.String(20), nullable=True),
        sa.Column("driver_license", sa.String(50), nullable=True),
        sa.Column("equipment", sa.Text, nullable=True),
        sa.Column("oxygen_available", sa.Boolean, default=False),
        sa.Column("current_latitude", sa.Float, nullable=True),
        sa.Column("current_longitude", sa.Float, nullable=True),
        sa.Column("last_location_updated_at", sa.DateTime, nullable=True),
        sa.Column("base_latitude", sa.Float, nullable=True),
        sa.Column("base_longitude", sa.Float, nullable=True),
        sa.Column("current_patient_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("patients.id"), nullable=True),
        sa.Column("dispatch_time", sa.DateTime, nullable=True),
        sa.Column("eta_minutes", sa.Integer, nullable=True),
        sa.Column("is_deleted", sa.Boolean, default=False),
        sa.Column("created_at", sa.DateTime, default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, default=sa.func.now(), onupdate=sa.func.now()),
    )

    # conversations
    op.create_table(
        "conversations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("patient_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("patients.id", ondelete="CASCADE"), nullable=False),
        sa.Column("provider_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("providers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("message_id", sa.String(100), nullable=True, index=True),
        sa.Column("direction", sa.String(10), nullable=False),
        sa.Column("message_type", sa.String(20), nullable=False),
        sa.Column("content", sa.Text, nullable=True),
        sa.Column("media_url", sa.String(500), nullable=True),
        sa.Column("metadata", sa.JSON, default=dict),
        sa.Column("intent", sa.String(50), nullable=True),
        sa.Column("urgency_level", sa.String(20), nullable=True),
        sa.Column("agent_name", sa.String(50), nullable=True),
        sa.Column("is_deleted", sa.Boolean, default=False),
        sa.Column("created_at", sa.DateTime, default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, default=sa.func.now(), onupdate=sa.func.now()),
    )

    # medicine_orders
    op.create_table(
        "medicine_orders",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("patient_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("patients.id", ondelete="CASCADE"), nullable=False),
        sa.Column("provider_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("providers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", sa.Enum("pending", "confirmed", "processing", "shipped", "delivered", "cancelled", name="order_status"), default="pending"),
        sa.Column("total_amount", sa.Float, default=0.0),
        sa.Column("delivery_address", sa.Text, nullable=True),
        sa.Column("delivery_notes", sa.Text, nullable=True),
        sa.Column("items", sa.JSON, default=list),
        sa.Column("prescription_verified", sa.Boolean, default=False),
        sa.Column("prescription_url", sa.String(500), nullable=True),
        sa.Column("is_deleted", sa.Boolean, default=False),
        sa.Column("created_at", sa.DateTime, default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, default=sa.func.now(), onupdate=sa.func.now()),
    )

    # consents
    op.create_table(
        "consents",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("patient_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("patients.id", ondelete="CASCADE"), nullable=False),
        sa.Column("purpose", sa.String(100), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("granted", sa.Boolean, default=False),
        sa.Column("granted_at", sa.DateTime, nullable=True),
        sa.Column("expires_at", sa.DateTime, nullable=True),
        sa.Column("withdrawn_at", sa.DateTime, nullable=True),
        sa.Column("withdrawn_reason", sa.Text, nullable=True),
        sa.Column("consent_method", sa.String(50), default="whatsapp_button"),
        sa.Column("ip_address", sa.String(45), nullable=True),
        sa.Column("user_agent", sa.Text, nullable=True),
        sa.Column("is_deleted", sa.Boolean, default=False),
        sa.Column("created_at", sa.DateTime, default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, default=sa.func.now(), onupdate=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("consents")
    op.drop_table("medicine_orders")
    op.drop_table("conversations")
    op.drop_table("ambulances")
    op.drop_table("medicines")
    op.drop_table("lab_reports")
    op.drop_table("prescriptions")
    op.drop_table("appointments")
    op.drop_table("patients")
    op.drop_table("providers")
