"""Add provider WhatsApp token columns

Revision ID: 005
Revises: 004
Create Date: 2026-05-08 14:10:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "005"
down_revision: Union[str, None] = "004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("providers", sa.Column("whatsapp_access_token", sa.Text, nullable=True))
    op.add_column("providers", sa.Column("whatsapp_app_secret", sa.Text, nullable=True))


def downgrade() -> None:
    op.drop_column("providers", "whatsapp_app_secret")
    op.drop_column("providers", "whatsapp_access_token")
