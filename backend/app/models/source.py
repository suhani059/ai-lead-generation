from typing import Optional
from sqlalchemy import String, Float, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.core.database import Base
from backend.app.models.base import TimestampMixin


class Source(Base, TimestampMixin):
    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    source_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # company_website | press_release | public_registry | search_engine
    base_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    reliability_score: Mapped[float] = mapped_column(Float, default=0.8, nullable=False)


class PersonSource(Base, TimestampMixin):
    __tablename__ = "person_sources"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    person_id: Mapped[int] = mapped_column(
        ForeignKey("people.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source_id: Mapped[int] = mapped_column(
        ForeignKey("sources.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    extracted_snippet: Mapped[str] = mapped_column(Text, nullable=False)
    confidence_label: Mapped[str] = mapped_column(
        String(50),
        default="inferred",
        nullable=False,
    )  # verified | inferred | unavailable

    # Relationships
    person: Mapped["Person"] = relationship("Person", back_populates="evidence")
    source: Mapped["Source"] = relationship("Source")


class CompanySource(Base, TimestampMixin):
    __tablename__ = "company_sources"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(
        ForeignKey("companies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source_id: Mapped[int] = mapped_column(
        ForeignKey("sources.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    extracted_snippet: Mapped[str] = mapped_column(Text, nullable=False)

    # Relationships
    company: Mapped["Company"] = relationship("Company", back_populates="evidence")
    source: Mapped["Source"] = relationship("Source")
