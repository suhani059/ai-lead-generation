from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.provider_quota import ProviderQuotaRecord
from backend.app.schemas.provider import ProviderQuota


class ProviderQuotaService:
    """Loads and persists provider quota states so exhausted APIs stay locked across requests."""

    def __init__(self, db: Session):
        self.db = db

    def get_or_sync(self, quota: ProviderQuota) -> ProviderQuota:
        """Load persisted quota state from DB and merge with configured active status."""
        stmt = select(ProviderQuotaRecord).where(
            ProviderQuotaRecord.provider_name == quota.provider_name
        )
        record = self.db.scalars(stmt).first()

        if not record:
            record = ProviderQuotaRecord(
                provider_name=quota.provider_name,
                is_active=quota.is_active,
                is_exhausted=quota.is_exhausted,
                remaining_credits=quota.remaining_credits,
                total_credits=quota.total_credits,
                reset_date=quota.reset_date,
                last_checked_at=quota.last_checked_at,
                error_message=quota.error_message,
            )
            self.db.add(record)
            self.db.commit()
            self.db.refresh(record)
            return quota

        # Auto-unlock only if reset_date has legitimately passed
        now = datetime.now(timezone.utc)
        if record.is_exhausted and record.reset_date:
            reset_dt = record.reset_date
            if reset_dt.tzinfo is None:
                reset_dt = reset_dt.replace(tzinfo=timezone.utc)
            if now >= reset_dt:
                record.is_exhausted = False
                record.error_message = None
                self.db.commit()

        # Sync DB state onto in-memory quota object (never re-enable if exhausted)
        quota.is_exhausted = record.is_exhausted
        if record.remaining_credits is not None:
            quota.remaining_credits = record.remaining_credits
        if record.total_credits is not None:
            quota.total_credits = record.total_credits
        quota.reset_date = record.reset_date
        quota.last_checked_at = record.last_checked_at
        if record.error_message:
            quota.error_message = record.error_message
        return quota

    def save(self, quota: ProviderQuota) -> None:
        """Persist updated credits or exhaustion flags back to the database."""
        stmt = select(ProviderQuotaRecord).where(
            ProviderQuotaRecord.provider_name == quota.provider_name
        )
        record = self.db.scalars(stmt).first()
        if not record:
            record = ProviderQuotaRecord(provider_name=quota.provider_name)
            self.db.add(record)

        record.is_active = quota.is_active
        record.is_exhausted = quota.is_exhausted
        record.remaining_credits = quota.remaining_credits
        record.total_credits = quota.total_credits
        record.reset_date = quota.reset_date
        record.last_checked_at = quota.last_checked_at or datetime.now(timezone.utc)
        record.error_message = quota.error_message
        self.db.commit()
