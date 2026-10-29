from datetime import datetime, timezone
from typing import Optional, Dict, Any
from sqlalchemy import String, Integer, Boolean, DateTime, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.core.database import Base
from backend.app.models.base import TimestampMixin


class EmailVerification(Base, TimestampMixin):
    __tablename__ = "email_verifications"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    person_id: Mapped[int] = mapped_column(
        ForeignKey("people.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    status: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # verified | invalid | inferred | risky
    mx_valid: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    smtp_valid: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    provider: Mapped[str] = mapped_column(
        String(100), default="DNS-MX-Engine", nullable=False
    )
    provider_response: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    verified_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    person: Mapped["Person"] = relationship("Person", back_populates="email_verifications")
