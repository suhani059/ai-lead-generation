from datetime import datetime
from typing import Optional
from sqlalchemy import String, Text, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from backend.app.core.database import Base
from backend.app.models.base import TimestampMixin


class RemovalRequest(Base, TimestampMixin):
    __tablename__ = "removal_requests"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    subject_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    subject_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    subject_profile_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True, index=True)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(
        String(50), default="pending_admin_review", nullable=False
    )  # pending_admin_review | no_match_manual_review | processed | rejected
    verification_token: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    processed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
