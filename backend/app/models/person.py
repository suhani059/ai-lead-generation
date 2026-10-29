from typing import Optional
from sqlalchemy import String, ForeignKey, UniqueConstraint, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.core.database import Base
from backend.app.models.base import TimestampMixin


class Person(Base, TimestampMixin):
    __tablename__ = "people"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(
        ForeignKey("companies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    full_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    normalized_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    job_title: Mapped[str] = mapped_column(String(255), nullable=False)
    normalized_title: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    role_family: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    seniority_level: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, index=True)
    location: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    country: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)

    # Public Profile & Reachability
    profile_url: Mapped[Optional[str]] = mapped_column(String(500), unique=True, nullable=True, index=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    email_status: Mapped[str] = mapped_column(
        String(50),
        default="unavailable",
        nullable=False,
    )  # verified | inferred | unavailable
    email_inferred_pattern: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    company: Mapped["Company"] = relationship("Company", back_populates="people")
    evidence: Mapped[list["PersonSource"]] = relationship(
        "PersonSource",
        back_populates="person",
        cascade="all, delete-orphan",
    )
    email_verifications: Mapped[list["EmailVerification"]] = relationship(
        "EmailVerification",
        back_populates="person",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        UniqueConstraint(
            "normalized_name",
            "company_id",
            "normalized_title",
            name="uq_person_name_company_title",
        ),
    )
