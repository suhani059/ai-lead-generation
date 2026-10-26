"""create companies and people tables

Revision ID: 001
Revises: None
Create Date: 2026-10-26 16:50:00

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create companies table
    op.create_table(
        "companies",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("normalized_name", sa.String(length=255), nullable=False),
        sa.Column("domain", sa.String(length=255), nullable=False),
        sa.Column("normalized_domain", sa.String(length=255), nullable=False),
        sa.Column("website", sa.String(length=500), nullable=True),
        sa.Column("industry", sa.String(length=150), nullable=True),
        sa.Column("normalized_industry", sa.String(length=150), nullable=True),
        sa.Column("location", sa.String(length=255), nullable=True),
        sa.Column("country", sa.String(length=100), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("domain", name="uq_companies_domain"),
    )
    op.create_index("ix_companies_name", "companies", ["name"])
    op.create_index("ix_companies_normalized_name", "companies", ["normalized_name"])
    op.create_index("ix_companies_domain", "companies", ["domain"])
    op.create_index("ix_companies_normalized_domain", "companies", ["normalized_domain"])
    op.create_index("ix_companies_industry", "companies", ["industry"])
    op.create_index("ix_companies_country", "companies", ["country"])

    # 2. Create people table
    op.create_table(
        "people",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("company_id", sa.Integer(), nullable=False),
        sa.Column("full_name", sa.String(length=255), nullable=False),
        sa.Column("normalized_name", sa.String(length=255), nullable=False),
        sa.Column("job_title", sa.String(length=255), nullable=False),
        sa.Column("normalized_title", sa.String(length=255), nullable=False),
        sa.Column("role_family", sa.String(length=100), nullable=True),
        sa.Column("seniority_level", sa.String(length=50), nullable=True),
        sa.Column("location", sa.String(length=255), nullable=True),
        sa.Column("country", sa.String(length=100), nullable=True),
        sa.Column("profile_url", sa.String(length=500), nullable=True),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("email_status", sa.String(length=50), server_default="unavailable", nullable=False),
        sa.Column("email_inferred_pattern", sa.String(length=100), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("profile_url", name="uq_people_profile_url"),
        sa.UniqueConstraint(
            "normalized_name",
            "company_id",
            "normalized_title",
            name="uq_person_name_company_title",
        ),
    )
    op.create_index("ix_people_company_id", "people", ["company_id"])
    op.create_index("ix_people_full_name", "people", ["full_name"])
    op.create_index("ix_people_normalized_name", "people", ["normalized_name"])
    op.create_index("ix_people_normalized_title", "people", ["normalized_title"])
    op.create_index("ix_people_role_family", "people", ["role_family"])
    op.create_index("ix_people_seniority_level", "people", ["seniority_level"])
    op.create_index("ix_people_country", "people", ["country"])
    op.create_index("ix_people_profile_url", "people", ["profile_url"])
    op.create_index("ix_people_email", "people", ["email"])


def downgrade() -> None:
    op.drop_table("people")
    op.drop_table("companies")
