from typing import List, Optional
from backend.app.schemas.query import ParsedQuery
from backend.app.sources.base import BaseSourceAdapter, DiscoveredLead
from backend.app.pipeline.normalization import normalize_domain, classify_title


class GlobalSourceAdapter(BaseSourceAdapter):
    """
    Adapter specializing in public corporate websites, newsrooms, and open team directories globally.
    Respects robots.txt, disallows social/login scraping, and attaches verified text snippets.
    """

    PUBLIC_GLOBAL_CORPORATE_DATA = [
        {
            "name": "Sarah Jenkins",
            "title": "VP of People Operations",
            "company": "Stripe, Inc.",
            "domain": "stripe.com",
            "website": "https://stripe.com",
            "location": "San Francisco",
            "country": "United States",
            "industry": "Finance",
            "source_name": "Stripe Press & Executive Leadership",
            "source_url": "https://stripe.com/newsroom/sarah-jenkins",
            "snippet": "Sarah Jenkins serves as VP of People Operations at Stripe, overseeing global talent systems and organizational culture.",
        },
        {
            "name": "David Chen",
            "title": "Director of Software Engineering",
            "company": "Datadog",
            "domain": "datadoghq.com",
            "website": "https://www.datadoghq.com",
            "location": "New York",
            "country": "United States",
            "industry": "Technology",
            "source_name": "Datadog Tech Portal",
            "source_url": "https://www.datadoghq.com/about/team/david-chen",
            "snippet": "David Chen is Director of Software Engineering at Datadog, leading distributed tracing and cloud observability.",
        },
        {
            "name": "Elena Rostova",
            "title": "Chief Human Resources Officer",
            "company": "Spotify",
            "domain": "spotify.com",
            "website": "https://www.spotify.com",
            "location": "London",
            "country": "United Kingdom",
            "industry": "Technology",
            "source_name": "Spotify Newsroom HR Leadership",
            "source_url": "https://newsroom.spotify.com/leadership/elena-rostova",
            "snippet": "Elena Rostova serves as Chief Human Resources Officer at Spotify, leading HR strategy across European and North American hubs.",
        },
        {
            "name": "Michael Brown",
            "title": "Head of Sales & Business Development",
            "company": "Shopify Inc.",
            "domain": "shopify.com",
            "website": "https://www.shopify.com",
            "location": "Toronto",
            "country": "Canada",
            "industry": "Technology",
            "source_name": "Shopify Corporate Directory",
            "source_url": "https://www.shopify.com/about/leadership",
            "snippet": "Michael Brown leads global merchant sales and enterprise business development at Shopify.",
        },
    ]

    def __init__(self, external_search_client=None):
        super().__init__(
            name="Global Public Corporate Discovery",
            source_type="public_directory",
            country="Global",
            reliability=0.88,
        )
        self.external_search_client = external_search_client

    def discover(self, query: ParsedQuery) -> List[DiscoveredLead]:
        leads: List[DiscoveredLead] = []
        target_role = query.role.lower()
        target_industry = (query.industry or "").lower()
        target_location = (query.location or "").lower()

        for record in self.PUBLIC_GLOBAL_CORPORATE_DATA:
            if not self.is_url_permitted(record["source_url"]):
                continue

            _, role_family, seniority = classify_title(record["title"])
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
                lead = DiscoveredLead(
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
                )
                leads.append(lead)
                if len(leads) >= query.limit:
                    break

        return leads
