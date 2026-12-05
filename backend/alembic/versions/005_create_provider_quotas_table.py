"""create provider_quotas table

Revision ID: 005
Revises: 004
Create Date: 2026-12-05 18:16:00

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "005"
down_revision: Union[str, None] = "004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "provider_quotas",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("provider_name", sa.String(length=100), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("is_exhausted", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("remaining_credits", sa.Integer(), nullable=True),
        sa.Column("total_credits", sa.Integer(), nullable=True),
        sa.Column("reset_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_checked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("provider_name"),
    )
    op.create_index("ix_provider_quotas_provider_name", "provider_quotas", ["provider_name"])


def downgrade() -> None:
    op.drop_table("provider_quotas")
