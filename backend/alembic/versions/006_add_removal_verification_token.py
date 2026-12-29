"""add verification_token to removal_requests

Revision ID: 006
Revises: 005
Create Date: 2026-12-30 00:24:00

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "006"
down_revision: Union[str, None] = "005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "removal_requests",
        sa.Column("verification_token", sa.String(length=128), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("removal_requests", "verification_token")
