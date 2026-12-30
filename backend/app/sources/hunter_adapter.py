import logging
from datetime import datetime, timezone, timedelta
from typing import List, Optional, Dict, Any
import httpx

from backend.app.core.config import settings
from backend.app.schemas.query import ParsedQuery
from backend.app.schemas.provider import ProviderQuota
from backend.app.sources.base import BaseSourceAdapter, DiscoveredLead
from backend.app.pipeline.normalization import normalize_domain, classify_title

logger = logging.getLogger(__name__)

HUNTER_DEPARTMENT_MAP = {
    "Human Resources": "hr",
    "Engineering": "it",
    "Sales": "sales",
    "Marketing": "marketing",
    "Finance": "finance",
    "Executive": "executive",
    "Management": "management",
}

HUNTER_SENIORITY_MAP = {
    "C-Level": "executive",
    "VP": "executive",
    "Director": "executive",
    "Manager": "senior",
    "Senior": "senior",
    "Entry": "junior",
}

COUNTRY_ISO_MAP = {
    "India": "IN",
    "United States": "US",
    "United Kingdom": "GB",
    "Canada": "CA",
    "Singapore": "SG",
    "Germany": "DE",
    "Australia": "AU",
}

INDUSTRY_HUNTER_MAP = {
    "Technology": "IT Services and IT Consulting",
    "Finance": "Financial Services",
    "Healthcare": "Hospitals and Health Care",
    "E-Commerce": "Retail",
    "Education": "Education",
}


class HunterSourceAdapter(BaseSourceAdapter):
    """
    Primary Lead Discovery Adapter using Hunter.io API v2.
    - When a specific company/domain is requested, calls /v2/domain-search directly.
    - For general searches (no specific company), uses /v2/discover to locate real matching
      company domains first instead of hardcoding a single company.
    Tracks remaining credits and locks automatically on HTTP 402/429.
    """

    BASE_URL = "https://api.hunter.io/v2"

    def __init__(self, api_key: Optional[str] = None):
        super().__init__(
            name="Hunter.io Professional Intelligence",
            source_type="commercial_api",
            country="Global",
            reliability=0.95,
        )
        self.api_key = settings.HUNTER_API_KEY if api_key is None else api_key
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
                    reset_raw = data.get("reset_date")
                    parsed_reset = None
                    if reset_raw:
                        try:
                            parsed_reset = datetime.fromisoformat(str(reset_raw).replace("Z", "+00:00"))
                        except ValueError:
                            parsed_reset = None
                    if self.quota.remaining_credits == 0:
                        self.quota.mark_exhausted(
                            "0 free search credits remaining on Hunter.io",
                            reset_at=parsed_reset or (datetime.now(timezone.utc) + timedelta(days=30)),
                        )
                elif res.status_code == 429:
                    retry_hdr = res.headers.get("Retry-After")
                    cooldown = int(retry_hdr) if retry_hdr and retry_hdr.isdigit() else 60
                    self.quota.mark_exhausted(
                        "Hunter.io rate limit exceeded (HTTP 429 cooldown)",
                        cooldown_seconds=cooldown,
                        preserve_credits=True,
                    )
                elif res.status_code == 402:
                    self.quota.mark_exhausted(
                        "Hunter.io credits exhausted (HTTP 402)",
                        reset_at=datetime.now(timezone.utc) + timedelta(days=30),
                    )
                elif res.status_code == 401:
                    self.quota.is_active = False
                    self.quota.error_message = "Invalid or unauthorized Hunter.io API key"
        except Exception as e:
            logger.warning("Failed to refresh Hunter.io quota: %s", e)

        return self.quota

    def _discover_domains_for_general_query(
        self, client: httpx.Client, query: ParsedQuery, max_domains: int = 3
    ) -> List[str]:
        """
        Use Hunter's POST /v2/discover endpoint to dynamically find real companies
        matching country/industry filters instead of falling back to one hardcoded domain.
        """
        body: Dict[str, Any] = {"limit": max_domains}

        iso = COUNTRY_ISO_MAP.get(query.country)
        if iso:
            body["headquarters_location"] = {"include": [{"country": iso}]}

        if query.industry:
            hunter_ind = INDUSTRY_HUNTER_MAP.get(query.industry, query.industry)
            body["industry"] = {"include": [hunter_ind]}

        if "headquarters_location" not in body and "industry" not in body:
            body["query"] = query.raw_query

        try:
            res = client.post(
                f"{self.BASE_URL}/discover",
                params={"api_key": self.api_key},
                json=body,
            )
            if res.status_code == 429:
                retry_hdr = res.headers.get("Retry-After")
                cooldown = int(retry_hdr) if retry_hdr and retry_hdr.isdigit() else 60
                self.quota.mark_exhausted(
                    "Hunter.io rate limit exceeded (HTTP 429 cooldown)",
                    cooldown_seconds=cooldown,
                    preserve_credits=True,
                )
                return []
            if res.status_code == 402:
                self.quota.mark_exhausted(
                    "Hunter.io credits exhausted (HTTP 402)",
                    reset_at=datetime.now(timezone.utc) + timedelta(days=30),
                )
                return []
            if res.status_code != 200:
                logger.warning("Hunter.io /v2/discover returned status %d", res.status_code)
                return []

            items = res.json().get("data") or []
            domains = []
            for item in items:
                dom = normalize_domain(item.get("domain") or "")
                if dom and dom not in domains:
                    domains.append(dom)
            return domains[:max_domains]
        except Exception as e:
            logger.warning("Hunter.io /v2/discover failed: %s", e)
            return []

    def _search_single_target(
        self,
        client: httpx.Client,
        query: ParsedQuery,
        target_domain: Optional[str],
        target_company: Optional[str],
        limit: int,
    ) -> List[DiscoveredLead]:
        if not self.quota.can_call:
            return []

        params: Dict[str, Any] = {
            "api_key": self.api_key,
            "limit": limit,
        }
        if target_domain:
            params["domain"] = target_domain
        elif target_company:
            params["company"] = target_company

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

        res = client.get(f"{self.BASE_URL}/domain-search", params=params)

        remaining = res.headers.get("X-RateLimit-Remaining")
        if remaining is not None and remaining.isdigit():
            self.quota.remaining_credits = int(remaining)

        if res.status_code == 429:
            retry_hdr = res.headers.get("Retry-After")
            cooldown = int(retry_hdr) if retry_hdr and retry_hdr.isdigit() else 60
            self.quota.mark_exhausted(
                "Hunter.io rate limit exceeded (HTTP 429 cooldown)",
                cooldown_seconds=cooldown,
                preserve_credits=True,
            )
            return []

        if res.status_code == 402:
            self.quota.mark_exhausted(
                "Hunter.io credits exhausted (HTTP 402)",
                reset_at=datetime.now(timezone.utc) + timedelta(days=30),
            )
            return []

        if res.status_code != 200:
            logger.warning("Hunter.io returned status %d: %s", res.status_code, res.text)
            return []

        data = res.json().get("data", {})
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
            verification = item.get("verification") or {}
            ver_status = (verification.get("status") or "").lower()

            # Label verified only when Hunter explicitly marks verification valid or very high corroborated score
            if ver_status == "valid" or email_conf >= 90:
                email_status = "verified"
            elif email_val:
                email_status = "inferred"
            else:
                email_status = "unavailable"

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
                    email_status=email_status,
                    source_name="Hunter.io Domain Intelligence",
                    source_url=primary_source_url,
                    extracted_snippet=f"Lead sourced via Hunter.io ({company_domain}). Confidence: {email_conf}%.",
                    source_reliability=0.95,
                    is_demo=False,
                )
            )

        self.quota.record_usage(credits_spent=1)
        return discovered

    def discover(self, query: ParsedQuery) -> List[DiscoveredLead]:
        """
        Fetch real professional leads from Hunter.io API v2.
        Never calls if quota is exhausted and never substitutes a single hardcoded company.
        """
        if not self.quota.can_call or not self.api_key:
            logger.info("Hunter.io bypassed: provider is inactive or exhausted")
            return []

        max_leads = min(query.limit, settings.HUNTER_MAX_SEARCH_LEADS)
        company_val = getattr(query, "company", None)

        try:
            with httpx.Client(timeout=15.0) as client:
                if company_val:
                    target_domain = normalize_domain(company_val) if "." in company_val else None
                    target_company = None if target_domain else company_val
                    return self._search_single_target(client, query, target_domain, target_company, max_leads)

                # General search (no explicit company): discover matching company domains dynamically
                discovered_domains = self._discover_domains_for_general_query(client, query, max_domains=3)
                if not discovered_domains:
                    return []

                all_leads: List[DiscoveredLead] = []
                per_domain_limit = max(2, max_leads // len(discovered_domains))
                for dom in discovered_domains:
                    if not self.quota.can_call or len(all_leads) >= max_leads:
                        break
                    batch = self._search_single_target(client, query, dom, None, per_domain_limit)
                    all_leads.extend(batch)

                return all_leads[:max_leads]

        except Exception as e:
            logger.error("Hunter.io request failed: %s", e)
            return []
