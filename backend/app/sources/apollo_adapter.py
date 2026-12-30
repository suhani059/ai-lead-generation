import logging
from datetime import datetime, timezone, timedelta
from typing import List, Optional, Dict, Any
import httpx

from backend.app.core.config import settings
from backend.app.schemas.query import ParsedQuery
from backend.app.schemas.provider import ProviderQuota
from backend.app.sources.base import BaseSourceAdapter, DiscoveredLead
from backend.app.pipeline.normalization import normalize_domain

logger = logging.getLogger(__name__)

# Map normalized seniority ranks to Apollo seniorities
APOLLO_SENIORITY_MAP = {
    "C-Level": "c_suite",
    "VP": "vp",
    "Director": "director",
    "Manager": "manager",
    "Senior": "senior",
    "Entry": "entry",
}


class ApolloSourceAdapter(BaseSourceAdapter):
    """
    Secondary Lead Discovery Adapter using Apollo.io People Search API.
    Acts as the immediate fallback when Hunter.io quota is exhausted.
    """

    BASE_URL = "https://api.apollo.io/v1"

    def __init__(self, api_key: Optional[str] = None):
        super().__init__(
            name="Apollo.io B2B Intelligence",
            source_type="commercial_api",
            country="Global",
            reliability=0.92,
        )
        self.api_key = settings.APOLLO_API_KEY if api_key is None else api_key
        self.quota = ProviderQuota(
            provider_name="Apollo.io",
            is_active=bool(self.api_key),
            remaining_credits=None,
        )

    def discover(self, query: ParsedQuery) -> List[DiscoveredLead]:
        """
        Fetch real professional leads from Apollo.io.
        Never calls if quota is exhausted.
        """
        # Guard 1: Provider disabled or exhausted
        if not self.quota.can_call:
            logger.info("Apollo.io bypassed: provider is inactive or exhausted")
            return []

        # Guard 2: Missing API key
        if not self.api_key:
            logger.info("Apollo.io bypassed: no API key configured")
            return []

        limit = min(query.limit, settings.APOLLO_MAX_SEARCH_LEADS)

        # Build Apollo search criteria
        payload: Dict[str, Any] = {
            "api_key": self.api_key,
            "page": 1,
            "per_page": limit,
        }

        # Role and Title filters
        if query.role:
            payload["person_titles"] = [query.role]

        # Seniority filter
        apollo_sen = APOLLO_SENIORITY_MAP.get(query.seniority)
        if apollo_sen:
            payload["person_seniorities"] = [apollo_sen]

        # Country / Location filter
        if query.country and query.country != "Global":
            payload["person_locations"] = [query.country]
        if query.location:
            payload["person_locations"] = [query.location]

        # Target company / domain
        company_val = getattr(query, "company", None)
        if company_val:
            if "." in company_val:
                payload["q_organization_domains"] = normalize_domain(company_val)
            else:
                payload["q_keywords"] = company_val

        headers = {
            "Content-Type": "application/json",
            "Cache-Control": "no-cache",
            "X-Api-Key": self.api_key,
        }

        try:
            with httpx.Client(timeout=15.0) as client:
                res = client.post(
                    f"{self.BASE_URL}/mixed_people/search",
                    headers=headers,
                    json=payload,
                )

                # Parse Rate-Limit headers
                remaining = res.headers.get("X-RateLimit-Remaining")
                if remaining is not None and remaining.isdigit():
                    self.quota.remaining_credits = int(remaining)

                if res.status_code == 429:
                    retry_hdr = res.headers.get("Retry-After")
                    cooldown = int(retry_hdr) if retry_hdr and retry_hdr.isdigit() else 60
                    self.quota.mark_exhausted(
                        "Apollo.io rate limit exceeded (HTTP 429 cooldown)",
                        cooldown_seconds=cooldown,
                        preserve_credits=True,
                    )
                    return []

                if res.status_code == 402:
                    self.quota.mark_exhausted(
                        "Apollo.io credits exhausted (HTTP 402)",
                        reset_at=datetime.now(timezone.utc) + timedelta(days=30),
                    )
                    return []

                if res.status_code != 200:
                    logger.warning("Apollo.io returned status %d: %s", res.status_code, res.text)
                    return []

                data = res.json()
                people = data.get("people", [])

                discovered: List[DiscoveredLead] = []
                for p in people:
                    name = p.get("name") or f"{p.get('first_name', '')} {p.get('last_name', '')}".strip()
                    if not name:
                        continue

                    title = p.get("title") or query.role
                    org = p.get("organization") or {}
                    company_name = org.get("name") or "Unknown"
                    domain = org.get("primary_domain") or normalize_domain(org.get("website_url", ""))
                    website = org.get("website_url") or (f"https://{domain}" if domain else None)
                    location = p.get("city") or p.get("state") or query.location or query.country

                    # Email resolution and status
                    email = p.get("email")
                    raw_email_status = p.get("email_status", "").lower()
                    if email and ("verified" in raw_email_status or raw_email_status == "valid"):
                        email_status = "verified"
                    elif email:
                        email_status = "inferred"
                    else:
                        email_status = "unavailable"

                    # Public reference url
                    ref_url = f"https://app.apollo.io/#/people?findLead={domain}"

                    discovered.append(
                        DiscoveredLead(
                            full_name=name,
                            job_title=title,
                            company_name=company_name,
                            company_domain=domain or "unspecified.com",
                            company_website=website,
                            location=location,
                            country=p.get("country") or query.country,
                            email=email,
                            email_status=email_status,
                            source_name="Apollo.io B2B Intelligence",
                            source_url=ref_url,
                            extracted_snippet=f"Professional record verified via Apollo.io directory ({company_name} - {domain}).",
                            source_reliability=0.92,
                        )
                    )

                self.quota.record_usage(credits_spent=1)
                return discovered

        except Exception as e:
            logger.error("Apollo.io request failed: %s", e)
            return []
