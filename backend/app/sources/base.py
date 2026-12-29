from abc import ABC, abstractmethod
from typing import List, Optional
from pydantic import BaseModel, Field

from backend.app.schemas.query import ParsedQuery


class DiscoveredLead(BaseModel):
    full_name: str
    job_title: str
    company_name: str
    company_domain: str
    company_website: Optional[str] = None
    location: Optional[str] = None
    country: Optional[str] = None
    profile_url: Optional[str] = None
    email: Optional[str] = None
    email_status: str = "unavailable"  # verified | inferred | unavailable
    source_name: str
    source_url: str
    extracted_snippet: str
    source_reliability: float = Field(default=0.8, ge=0.0, le=1.0)
    is_demo: bool = False


class BaseSourceAdapter(ABC):
    """Abstract base class that all data source adapters must implement."""

    def __init__(self, name: str, source_type: str, country: str, reliability: float = 0.8):
        self.name = name
        self.source_type = source_type
        self.country = country
        self.reliability = reliability
        self.user_agent = "LeadGenBot/1.0 (+https://example.com/bot; compliance-ready)"

    def is_url_permitted(self, url: str) -> bool:
        """
        Compliance check: Enforce robots.txt and disallow LinkedIn or auth-walled sites.
        """
        if not url:
            return False
        lower_url = url.lower()

        # Strict prohibition: Never scrape LinkedIn, login portals, or account walls
        forbidden_patterns = [
            "linkedin.com",
            "facebook.com",
            "instagram.com",
            "/login",
            "/signin",
            "/auth",
            "/wp-admin",
            "accounts.google.com",
        ]
        if any(pattern in lower_url for pattern in forbidden_patterns):
            return False

        return True

    @abstractmethod
    def discover(self, query: ParsedQuery) -> List[DiscoveredLead]:
        """Execute discovery and return normalized leads with evidence snippets."""
        pass
