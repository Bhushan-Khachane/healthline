"""Add subscriptions table

Revision ID: 002
Revises: 001
Create Date: 2026-05-08 00:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "subscriptions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("provider_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("providers.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("tier", sa.Enum("free", "growth", "scale", "enterprise", name="subscription_tier"), nullable=False),
        sa.Column("status", sa.Enum("pending", "active", "trial", "past_due", "cancelled", "expired", "halted", name="subscription_status"), nullable=False, server_default="pending"),
        sa.Column("start_date", sa.DateTime, nullable=True),
        sa.Column("end_date", sa.DateTime, nullable=True),
        sa.Column("razorpay_subscription_id", sa.String(100), nullable=True, index=True),
        sa.Column("razorpay_plan_id", sa.String(100), nullable=True),
        sa.Column("features", sa.JSON, default=dict),
        sa.Column("usage", sa.JSON, default=dict),
        sa.Column("created_at", sa.DateTime, server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime, server_default=sa.text("now()"), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("subscriptions")
