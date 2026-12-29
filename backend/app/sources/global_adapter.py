from typing import List
from backend.app.schemas.query import ParsedQuery
from backend.app.sources.base import BaseSourceAdapter, DiscoveredLead
from backend.app.pipeline.normalization import normalize_domain, classify_title


class GlobalSourceAdapter(BaseSourceAdapter):
    """
    Offline demo fallback adapter using explicitly fictional RFC 2606 (.example) global companies.
    Used ONLY when live commercial API keys (Hunter.io / Apollo.io) are unconfigured or exhausted.
    All records are explicitly flagged as fictional demo data (`is_demo=True`), never `"verified"`.
    """

    FICTIONAL_GLOBAL_DEMO_DATA = [
        {
            "name": "Claire Bennett (Demo)",
            "title": "VP of People Operations",
            "company": "Northstar Pay Inc. (Demo)",
            "domain": "northstar-pay.example",
            "website": "https://northstar-pay.example",
            "location": "San Francisco",
            "country": "United States",
            "industry": "Finance",
            "source_name": "[DEMO] Fictional Global Executive Directory",
            "source_url": "https://northstar-pay.example/demo/leadership",
            "snippet": "[FICTIONAL DEMO DATA - NOT REAL] Synthetic benchmark record for People Operations roles in the US.",
        },
        {
            "name": "Marcus Vance (Demo)",
            "title": "Director of Software Engineering",
            "company": "Cobalt Observability Corp. (Demo)",
            "domain": "cobalt-obs.example",
            "website": "https://cobalt-obs.example",
            "location": "New York",
            "country": "United States",
            "industry": "Technology",
            "source_name": "[DEMO] Fictional Global Engineering Directory",
            "source_url": "https://cobalt-obs.example/demo/team",
            "snippet": "[FICTIONAL DEMO DATA - NOT REAL] Synthetic benchmark record for Engineering leadership in New York.",
        },
        {
            "name": "Ingrid Lindqvist (Demo)",
            "title": "Chief Human Resources Officer",
            "company": "Fjord Stream Ltd. (Demo)",
            "domain": "fjord-stream.example",
            "website": "https://fjord-stream.example",
            "location": "London",
            "country": "United Kingdom",
            "industry": "Technology",
            "source_name": "[DEMO] Fictional Global HR Directory",
            "source_url": "https://fjord-stream.example/demo/hr",
            "snippet": "[FICTIONAL DEMO DATA - NOT REAL] Synthetic benchmark record for HR executive roles in London.",
        },
    ]

    def __init__(self, external_search_client=None):
        super().__init__(
            name="Global Fictional Demo Fallback",
            source_type="demo_fallback",
            country="Global",
            reliability=0.55,
        )
        self.external_search_client = external_search_client

    def discover(self, query: ParsedQuery) -> List[DiscoveredLead]:
        leads: List[DiscoveredLead] = []
        target_role = query.role.lower()
        target_industry = (query.industry or "").lower()
        target_location = (query.location or "").lower()

        for record in self.FICTIONAL_GLOBAL_DEMO_DATA:
            if not self.is_url_permitted(record["source_url"]):
                continue

            _, role_family, _ = classify_title(record["title"])
            role_matches = (
                target_role in record["title"].lower()
                or (role_family and role_family.lower() in target_role)
                or any(w in record["title"].lower() for w in target_role.split())
            )

            industry_matches = True
            if target_industry:
                industry_matches = target_industry in record["industry"].lower()

            location_matches = True
            if target_location:
                location_matches = target_location in record["location"].lower()

            if role_matches and industry_matches and location_matches:
                leads.append(
                    DiscoveredLead(
                        full_name=record["name"],
                        job_title=record["title"],
                        company_name=record["company"],
                        company_domain=normalize_domain(record["domain"]),
                        company_website=record["website"],
                        location=record["location"],
                        country=record["country"],
                        profile_url=record["source_url"],
                        email=None,
                        email_status="unavailable",
                        source_name=record["source_name"],
                        source_url=record["source_url"],
                        extracted_snippet=record["snippet"],
                        source_reliability=self.reliability,
                        is_demo=True,
                    )
                )
                if len(leads) >= query.limit:
                    break

        return leads
