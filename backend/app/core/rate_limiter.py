import time
from collections import defaultdict
from typing import Dict, List
from fastapi import Request, HTTPException, status
from backend.app.core.config import settings


class SlidingWindowRateLimiter:
    """
    In-memory sliding-window rate limiter for protecting endpoints from scraping/abuse.
    Enforces per-client quotas and minute-level bursts.
    """

    def __init__(self, requests_per_minute: int = 30, requests_per_day: int = 200):
        self.requests_per_minute = requests_per_minute
        self.requests_per_day = requests_per_day
        self._minute_buckets: Dict[str, List[float]] = defaultdict(list)
        self._day_buckets: Dict[str, List[float]] = defaultdict(list)

    def _get_client_key(self, request: Request) -> str:
        # Never trust X-Forwarded-For from arbitrary clients; only honor it behind an explicit trusted proxy.
        direct_ip = request.client.host if request.client else "unknown_client"
        if direct_ip in settings.TRUSTED_PROXY_IPS:
            forwarded = request.headers.get("X-Forwarded-For")
            if forwarded:
                return forwarded.split(",")[0].strip()
        return direct_ip

    def check(self, request: Request) -> None:
        client_key = self._get_client_key(request)
        now = time.time()

        # 1. Check minute sliding window
        minute_cutoff = now - 60.0
        self._minute_buckets[client_key] = [
            ts for ts in self._minute_buckets[client_key] if ts > minute_cutoff
        ]
        if len(self._minute_buckets[client_key]) >= self.requests_per_minute:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded: Maximum {self.requests_per_minute} requests per minute.",
                headers={"Retry-After": "60"},
            )

        # 2. Check daily sliding window
        day_cutoff = now - 86400.0
        self._day_buckets[client_key] = [
            ts for ts in self._day_buckets[client_key] if ts > day_cutoff
        ]
        if len(self._day_buckets[client_key]) >= self.requests_per_day:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Daily search quota reached: Maximum {self.requests_per_day} requests per day.",
                headers={"Retry-After": "86400"},
            )

        # Log request timestamp
        self._minute_buckets[client_key].append(now)
        self._day_buckets[client_key].append(now)


# Standard default rate limiter instance
standard_limiter = SlidingWindowRateLimiter(requests_per_minute=40, requests_per_day=300)
email_limiter = SlidingWindowRateLimiter(requests_per_minute=15, requests_per_day=100)
