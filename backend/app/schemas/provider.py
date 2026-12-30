from datetime import datetime, timezone, timedelta
from typing import Optional
from pydantic import BaseModel


class ProviderQuota(BaseModel):
    """Tracks dynamic API quota, remaining calls, cooldowns, and renewal windows."""
    provider_name: str
    is_active: bool = True
    is_exhausted: bool = False
    remaining_credits: Optional[int] = None
    total_credits: Optional[int] = None
    reset_date: Optional[datetime] = None
    last_checked_at: Optional[datetime] = None
    error_message: Optional[str] = None

    def record_usage(self, credits_spent: int = 1, renewal_days: int = 30) -> None:
        """Decrement credits safely and set renewal reset_date when credits hit 0."""
        now = datetime.now(timezone.utc)
        self.last_checked_at = now
        if self.remaining_credits is not None:
            self.remaining_credits = max(0, self.remaining_credits - credits_spent)
            if self.remaining_credits == 0:
                self.is_exhausted = True
                if self.reset_date is None:
                    self.reset_date = now + timedelta(days=renewal_days)
                if not self.error_message:
                    self.error_message = "Monthly/free credits exhausted; awaiting renewal."

    def mark_exhausted(
        self,
        reason: str = "Quota limit reached",
        *,
        cooldown_seconds: Optional[int] = None,
        reset_at: Optional[datetime] = None,
        renewal_days: int = 30,
        preserve_credits: bool = False,
    ) -> None:
        """
        Lock provider on HTTP 429 (short cooldown) or credit exhaustion (renewal date).
        Always sets reset_date so exhaustion is never permanent.
        """
        now = datetime.now(timezone.utc)
        self.is_exhausted = True
        if not preserve_credits:
            self.remaining_credits = 0
        self.error_message = reason
        self.last_checked_at = now

        if reset_at is not None:
            self.reset_date = reset_at
        elif cooldown_seconds is not None:
            self.reset_date = now + timedelta(seconds=max(1, cooldown_seconds))
        elif self.reset_date is None:
            self.reset_date = now + timedelta(days=renewal_days)

    @property
    def can_call(self) -> bool:
        """Never call if deactivated, in active cooldown, or exhausted before reset_date."""
        if not self.is_active:
            return False
        now = datetime.now(timezone.utc)
        if self.is_exhausted:
            if self.reset_date is not None:
                reset_dt = self.reset_date
                if reset_dt.tzinfo is None:
                    reset_dt = reset_dt.replace(tzinfo=timezone.utc)
                if now >= reset_dt:
                    return True
            return False
        if self.remaining_credits is not None and self.remaining_credits <= 0:
            if self.reset_date is not None:
                reset_dt = self.reset_date
                if reset_dt.tzinfo is None:
                    reset_dt = reset_dt.replace(tzinfo=timezone.utc)
                if now >= reset_dt:
                    return True
            return False
        return True
