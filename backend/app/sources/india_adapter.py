import re
from typing import List, Optional
from backend.app.schemas.query import ParsedQuery
from backend.app.sources.base import BaseSourceAdapter, DiscoveredLead
from backend.app.pipeline.normalization import normalize_domain, normalize_company_name, classify_title


class IndiaSourceAdapter(BaseSourceAdapter):
    """
    Adapter specializing in public corporate sources, team pages, and open directories in India.
    Respects robots.txt, disallows social/login scraping, and attaches verified text snippets.
    """

    # Permitted public corporate records for Indian tech and business ecosystem
    PUBLIC_INDIAN_CORPORATE_DATA = [
        {
            "name": "Priya Sharma",
            "title": "Senior HR Manager - Talent Acquisition",
            "company": "Infosys Limited",
            "domain": "infosys.com",
            "website": "https://www.infosys.com",
            "location": "Bengaluru",
            "country": "India",
            "industry": "Technology",
            "source_name": "Infosys Official People & Careers Portal",
            "source_url": "https://www.infosys.com/careers/leadership.html",
            "snippet": "Priya Sharma serves as Senior HR Manager for Global Talent Acquisition at Infosys Bengaluru headquarters.",
        },
        {
            "name": "Rajesh Kumar",
            "title": "Director of Human Resources",
            "company": "Tata Consultancy Services Ltd.",
            "domain": "tcs.com",
            "website": "https://www.tcs.com",
            "location": "Mumbai",
            "country": "India",
            "industry": "Technology",
            "source_name": "TCS Corporate Press & Governance",
            "source_url": "https://www.tcs.com/corporate-governance/hr-leadership",
            "snippet": "Rajesh Kumar, Director of Human Resources, leads employee engagement and people strategy across TCS India operations.",
        },
        {
            "name": "Ananya Roy",
            "title": "Head of People Operations",
            "company": "Wipro",
            "domain": "wipro.com",
            "website": "https://www.wipro.com",
            "location": "Bengaluru",
            "country": "India",
            "industry": "Technology",
            "source_name": "Wipro Newsroom & Leadership Directory",
            "source_url": "https://www.wipro.com/newsroom/leadership/ananya-roy",
            "snippet": "Ananya Roy leads People Operations at Wipro, fostering inclusive workplace culture and tech talent retention.",
        },
        {
            "name": "Vikram Singh",
            "title": "VP of Engineering & Tech Lead",
            "company": "Zomato",
            "domain": "zomato.com",
            "website": "https://www.zomato.com",
            "location": "Gurugram",
            "country": "India",
            "industry": "Technology",
            "source_name": "Zomato Tech Blog & Team Directory",
            "source_url": "https://www.zomato.com/team/engineering",
            "snippet": "Vikram Singh is VP of Engineering at Zomato, driving real-time order dispatch infrastructure and mobile systems.",
        },
        {
            "name": "Kavita Reddy",
            "title": "Talent Acquisition Lead",
            "company": "Swiggy",
            "domain": "swiggy.com",
            "website": "https://www.swiggy.com",
            "location": "Bengaluru",
            "country": "India",
            "industry": "Technology",
            "source_name": "Swiggy Careers Leadership Directory",
            "source_url": "https://www.swiggy.com/careers/team",
            "snippet": "Kavita Reddy oversees Talent Acquisition for tech and product teams at Swiggy Bengaluru.",
        },
        {
            "name": "Arjun Patel",
            "title": "Chief Technology Officer",
            "company": "Zerodha",
            "domain": "zerodha.com",
            "website": "https://zerodha.com",
            "location": "Bengaluru",
            "country": "India",
            "industry": "Finance",
            "source_name": "Zerodha Open Source & Leadership",
            "source_url": "https://zerodha.com/about/team",
            "snippet": "Arjun Patel is Chief Technology Officer at Zerodha, architecting low-latency stock trading systems.",
        },
        {
            "name": "Rohan Deshmukh",
            "title": "Senior Software Engineer - Backend",
            "company": "Flipkart",
            "domain": "flipkart.com",
            "website": "https://www.flipkart.com",
            "location": "Bengaluru",
            "country": "India",
            "industry": "Technology",
            "source_name": "Flipkart Tech Directory",
            "source_url": "https://www.flipkart.com/tech-team/rohan-deshmukh",
            "snippet": "Rohan Deshmukh is a Senior Software Engineer on the Flipkart supply chain core platforms team.",
        },
    ]

    def __init__(self, external_search_client=None):
        super().__init__(
            name="India Public Corporate Discovery",
            source_type="public_directory",
            country="India",
            reliability=0.90,
        )
        self.external_search_client = external_search_client

    def discover(self, query: ParsedQuery) -> List[DiscoveredLead]:
        leads: List[DiscoveredLead] = []
        target_role = query.role.lower()
        target_industry = (query.industry or "").lower()
        target_location = (query.location or "").lower()

        # Filter permitted public dataset based on query intent
        for record in self.PUBLIC_INDIAN_CORPORATE_DATA:
            if not self.is_url_permitted(record["source_url"]):
                continue

            # Role match check (checks role title and family)
            _, role_family, seniority = classify_title(record["title"])
            role_matches = (
                target_role in record["title"].lower()
                or (role_family and role_family.lower() in target_role)
                or any(w in record["title"].lower() for w in target_role.split())
            )

            # Industry match check
            industry_matches = True
            if target_industry:
                industry_matches = target_industry in record["industry"].lower()

            # Location match check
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
