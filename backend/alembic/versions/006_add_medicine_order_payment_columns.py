"""Add medicine order payment columns

Revision ID: 006
Revises: 005
Create Date: 2026-05-08 14:35:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "006"
down_revision: Union[str, None] = "005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("medicine_orders", sa.Column("razorpay_order_id", sa.String(100), nullable=True, index=True))
    op.add_column("medicine_orders", sa.Column("payment_link_id", sa.String(100), nullable=True, index=True))
    op.add_column("medicine_orders", sa.Column("payment_status", sa.String(50), nullable=True, default="pending"))


def downgrade() -> None:
    op.drop_column("medicine_orders", "payment_status")
    op.drop_column("medicine_orders", "payment_link_id")
    op.drop_column("medicine_orders", "razorpay_order_id")
