from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field


class ProviderQuota(BaseModel):
    """Tracks dynamic API quota, remaining calls, and availability."""
    provider_name: str
    is_active: bool = True
    is_exhausted: bool = False
    remaining_credits: Optional[int] = None
    total_credits: Optional[int] = None
    reset_date: Optional[datetime] = None
    last_checked_at: Optional[datetime] = None
    error_message: Optional[str] = None

    def record_usage(self, credits_spent: int = 1) -> None:
        """Decrement credits safely and flag exhaustion."""
        if self.remaining_credits is not None:
            self.remaining_credits = max(0, self.remaining_credits - credits_spent)
            if self.remaining_credits == 0:
                self.is_exhausted = True

    def mark_exhausted(self, reason: str = "Quota limit reached") -> None:
        """Explicitly lock provider when HTTP 429 or 0 credits returned."""
        self.is_exhausted = True
        self.remaining_credits = 0
        self.error_message = reason
        self.last_checked_at = datetime.now(timezone.utc)

    @property
    def can_call(self) -> bool:
        """Never call if explicitly exhausted or deactivated."""
        if not self.is_active or self.is_exhausted:
            return False
        if self.remaining_credits is not None and self.remaining_credits <= 0:
            return False
        return True
