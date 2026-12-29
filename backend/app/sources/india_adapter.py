from typing import List
from backend.app.schemas.query import ParsedQuery
from backend.app.sources.base import BaseSourceAdapter, DiscoveredLead
from backend.app.pipeline.normalization import normalize_domain, classify_title


class IndiaSourceAdapter(BaseSourceAdapter):
    """
    Offline demo fallback adapter using explicitly fictional RFC 2606 (.example) Indian companies.
    Used ONLY when live commercial API keys (Hunter.io / Apollo.io) are unconfigured or exhausted.
    All records are explicitly flagged as fictional demo data (`is_demo=True`), never `"verified"`.
    """

    FICTIONAL_INDIA_DEMO_DATA = [
        {
            "name": "Aarav Mehta (Demo)",
            "title": "Senior HR Manager - Talent Acquisition",
            "company": "Meridian Cloud Pvt. Ltd. (Demo)",
            "domain": "meridian-cloud.example",
            "website": "https://meridian-cloud.example",
            "location": "Bengaluru",
            "country": "India",
            "industry": "Technology",
            "source_name": "[DEMO] Fictional India Tech Directory",
            "source_url": "https://meridian-cloud.example/demo/leadership",
            "snippet": "[FICTIONAL DEMO DATA - NOT REAL] Synthetic benchmark record for HR Manager role filtering in India.",
        },
        {
            "name": "Neha Kulkarni (Demo)",
            "title": "Director of Human Resources",
            "company": "Deccan FinTech Systems (Demo)",
            "domain": "deccan-fintech.example",
            "website": "https://deccan-fintech.example",
            "location": "Mumbai",
            "country": "India",
            "industry": "Finance",
            "source_name": "[DEMO] Fictional India FinTech Directory",
            "source_url": "https://deccan-fintech.example/demo/people",
            "snippet": "[FICTIONAL DEMO DATA - NOT REAL] Synthetic benchmark record for HR leadership in Mumbai.",
        },
        {
            "name": "Siddharth Nair (Demo)",
            "title": "VP of Engineering",
            "company": "Banyan SaaS Labs (Demo)",
            "domain": "banyan-saas.example",
            "website": "https://banyan-saas.example",
            "location": "Bengaluru",
            "country": "India",
            "industry": "Technology",
            "source_name": "[DEMO] Fictional India Engineering Portal",
            "source_url": "https://banyan-saas.example/demo/engineering",
            "snippet": "[FICTIONAL DEMO DATA - NOT REAL] Synthetic benchmark record for engineering leadership in Bengaluru.",
        },
        {
            "name": "Meera Iyer (Demo)",
            "title": "Chief Technology Officer",
            "company": "Vindhya Commerce Pvt. Ltd. (Demo)",
            "domain": "vindhya-commerce.example",
            "website": "https://vindhya-commerce.example",
            "location": "Hyderabad",
            "country": "India",
            "industry": "Technology",
            "source_name": "[DEMO] Fictional India Executive Directory",
            "source_url": "https://vindhya-commerce.example/demo/executives",
            "snippet": "[FICTIONAL DEMO DATA - NOT REAL] Synthetic benchmark record for C-level technology roles in India.",
        },
        {
            "name": "Rohan Kulkarni (Demo)",
            "title": "Senior Software Engineer - Backend",
            "company": "Kaveri Cloud Systems (Demo)",
            "domain": "kaveri-cloud.example",
            "website": "https://kaveri-cloud.example",
            "location": "Bengaluru",
            "country": "India",
            "industry": "Technology",
            "source_name": "[DEMO] Fictional India Engineering Directory",
            "source_url": "https://kaveri-cloud.example/demo/team",
            "snippet": "[FICTIONAL DEMO DATA - NOT REAL] Synthetic benchmark record for Software Engineer roles in Bengaluru.",
        },
    ]

    def __init__(self, external_search_client=None):
        super().__init__(
            name="India Fictional Demo Fallback",
            source_type="demo_fallback",
            country="India",
            reliability=0.55,
        )
        self.external_search_client = external_search_client

    def discover(self, query: ParsedQuery) -> List[DiscoveredLead]:
        leads: List[DiscoveredLead] = []
        target_role = query.role.lower()
        target_industry = (query.industry or "").lower()
        target_location = (query.location or "").lower()

        for record in self.FICTIONAL_INDIA_DEMO_DATA:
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
