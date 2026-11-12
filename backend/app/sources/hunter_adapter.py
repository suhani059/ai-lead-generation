import logging
from typing import List, Optional, Dict, Any
import httpx

from backend.app.core.config import settings
from backend.app.schemas.query import ParsedQuery
from backend.app.schemas.provider import ProviderQuota
from backend.app.sources.base import BaseSourceAdapter, DiscoveredLead
from backend.app.pipeline.normalization import normalize_domain, classify_title

logger = logging.getLogger(__name__)

# Map normalized role families to Hunter.io departments
HUNTER_DEPARTMENT_MAP = {
    "Human Resources": "hr",
    "Engineering": "it",
    "Sales": "sales",
    "Marketing": "marketing",
    "Finance": "finance",
    "Executive": "executive",
    "Management": "management",
}

# Map normalized seniority ranks to Hunter.io seniority levels
HUNTER_SENIORITY_MAP = {
    "C-Level": "executive",
    "VP": "executive",
    "Director": "executive",
    "Manager": "senior",
    "Senior": "senior",
    "Entry": "junior",
}


class HunterSourceAdapter(BaseSourceAdapter):
    """
    Primary Lead Discovery Adapter using Hunter.io Domain Search API.
    Tracks remaining free credits and rate limits with circuit-breaker protection.
    """

    BASE_URL = "https://api.hunter.io/v2"

    def __init__(self, api_key: Optional[str] = None):
        super().__init__(
            name="Hunter.io Professional Intelligence",
            source_type="commercial_api",
            country="Global",
            reliability=0.95,
        )
        self.api_key = api_key or settings.HUNTER_API_KEY
        self.quota = ProviderQuota(
            provider_name="Hunter.io",
            is_active=bool(self.api_key),
            remaining_credits=None,
        )

    def check_account_quota(self) -> ProviderQuota:
        """Query Hunter's /v2/account endpoint to check actual available credits."""
        if not self.api_key:
            self.quota.is_active = False
            return self.quota

        try:
            with httpx.Client(timeout=10.0) as client:
                res = client.get(
                    f"{self.BASE_URL}/account",
                    params={"api_key": self.api_key},
                )
                if res.status_code == 200:
                    data = res.json().get("data", {})
                    calls = data.get("calls", {})
                    available = calls.get("available", 0)
                    used = calls.get("used", 0)
                    self.quota.total_credits = available
                    self.quota.remaining_credits = max(0, available - used)
                    if self.quota.remaining_credits == 0:
                        self.quota.mark_exhausted("0 free search credits remaining on Hunter.io")
                elif res.status_code == 429:
                    self.quota.mark_exhausted("Hunter.io rate limit or quota exceeded (HTTP 429)")
                elif res.status_code == 401:
                    self.quota.is_active = False
                    self.quota.error_message = "Invalid or unauthorized Hunter.io API key"
        except Exception as e:
            logger.warning("Failed to refresh Hunter.io quota: %s", e)

        return self.quota

    def discover(self, query: ParsedQuery) -> List[DiscoveredLead]:
        """
        Fetch real professional leads from Hunter.io Domain Search API.
        Never calls if quota is exhausted.
        """
        # Guard 1: Provider disabled or exhausted
        if not self.quota.can_call:
            logger.info("Hunter.io bypassed: provider is inactive or exhausted")
            return []

        # Guard 2: Missing API key
        if not self.api_key:
            logger.info("Hunter.io bypassed: no API key configured")
            return []

        # Determine target domain or company from query
        target_domain = None
        target_company = None
        company_val = getattr(query, "company", None)
        if company_val:
            if "." in company_val:
                target_domain = normalize_domain(company_val)
            else:
                target_company = company_val

        # If no explicit company queried, derive default enterprise targets based on industry / country
        if not target_domain and not target_company:
            if query.country == "India":
                target_domain = "infosys.com"
            else:
                target_domain = "stripe.com"

        params: Dict[str, Any] = {
            "api_key": self.api_key,
            "limit": min(query.limit, settings.HUNTER_MAX_SEARCH_LEADS),
        }
        if target_domain:
            params["domain"] = target_domain
        elif target_company:
            params["company"] = target_company

        # Map department and seniority
        role_family = getattr(query, "role_family", None)
        sen_val = getattr(query, "seniority", None)
        if (not role_family or not sen_val) and query.role:
            _, derived_family, derived_sen = classify_title(query.role)
            role_family = role_family or derived_family
            sen_val = sen_val or derived_sen

        dept = HUNTER_DEPARTMENT_MAP.get(role_family)
        if dept:
            params["department"] = dept

        sen = HUNTER_SENIORITY_MAP.get(sen_val)
        if sen:
            params["seniority"] = sen

        try:
            with httpx.Client(timeout=15.0) as client:
                res = client.get(f"{self.BASE_URL}/domain-search", params=params)

                # Parse Rate-Limit headers
                remaining = res.headers.get("X-RateLimit-Remaining")
                if remaining is not None and remaining.isdigit():
                    self.quota.remaining_credits = int(remaining)

                if res.status_code == 429:
                    self.quota.mark_exhausted("Hunter.io quota/credits exhausted (HTTP 429)")
                    return []

                if res.status_code != 200:
                    logger.warning("Hunter.io returned status %d: %s", res.status_code, res.text)
                    return []

                payload = res.json()
                data = payload.get("data", {})
                emails = data.get("emails", [])
                company_name = data.get("organization") or target_company or target_domain or "Unknown"
                company_domain = data.get("domain") or target_domain or ""

                discovered: List[DiscoveredLead] = []
                for item in emails:
                    first = item.get("first_name") or ""
                    last = item.get("last_name") or ""
                    full_name = f"{first} {last}".strip()
                    if not full_name:
                        continue

                    job_title = item.get("position") or query.role
                    email_val = item.get("value")
                    email_conf = item.get("confidence", 0)

                    # Extract primary source citation
                    sources = item.get("sources") or []
                    primary_source_url = f"https://hunter.io/try/sources?domain={company_domain}"
                    if sources and isinstance(sources, list) and sources[0].get("uri"):
                        candidate_url = sources[0]["uri"]
                        if self.is_url_permitted(candidate_url):
                            primary_source_url = candidate_url

                    discovered.append(
                        DiscoveredLead(
                            full_name=full_name,
                            job_title=job_title,
                            company_name=company_name,
                            company_domain=company_domain,
                            company_website=f"https://{company_domain}" if company_domain else None,
                            location=query.location or query.country,
                            country=query.country,
                            email=email_val,
                            email_status="verified" if email_conf >= 85 else "inferred",
                            source_name="Hunter.io Domain Intelligence",
                            source_url=primary_source_url,
                            extracted_snippet=f"Real business lead verified via Hunter.io ({company_domain}). Confidence: {email_conf}%.",
                            source_reliability=0.95,
                        )
                    )

                self.quota.record_usage(credits_spent=1)
                return discovered

        except Exception as e:
            logger.error("Hunter.io request failed: %s", e)
            return []
