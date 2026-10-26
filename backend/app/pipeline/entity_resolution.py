from typing import Optional, NamedTuple
from sqlalchemy.orm import Session
from sqlalchemy import select

from backend.app.models.company import Company
from backend.app.models.person import Person
from backend.app.sources.base import DiscoveredLead
from backend.app.pipeline.normalization import (
    normalize_domain,
    normalize_company_name,
    normalize_person_name,
    classify_title,
)


class PersonResolutionResult(NamedTuple):
    person: Person
    status: str  # "exact_match" | "possible_match" | "new_person"
    notes: str


class EntityResolver:
    """
    Production entity resolution engine:
    1. Companies resolved domain-first.
    2. People resolved by strong identifiers first, then (name + company).
    3. Strict rule: Never merge two people only because their names match.
    4. Ambiguous candidates stored/tagged as 'possible_match'.
    """

    def __init__(self, db: Session):
        self.db = db

    def resolve_company(
        self,
        name: str,
        domain: str,
        website: Optional[str] = None,
        location: Optional[str] = None,
        country: Optional[str] = None,
        industry: Optional[str] = None,
    ) -> Company:
        clean_domain = normalize_domain(domain)
        norm_name = normalize_company_name(name)

        # 1. Domain-First Matching (Gold Standard for Corporate Entities)
        stmt = select(Company).where(Company.normalized_domain == clean_domain)
        existing = self.db.scalars(stmt).first()
        if existing:
            # Enrich existing record if fields were previously missing
            if not existing.website and website:
                existing.website = website
            if not existing.industry and industry:
                existing.industry = industry
            if not existing.location and location:
                existing.location = location
            if not existing.country and country:
                existing.country = country
            self.db.commit()
            return existing

        # 2. Create new company entity
        company = Company(
            name=name.strip(),
            normalized_name=norm_name,
            domain=clean_domain,
            normalized_domain=clean_domain,
            website=website or f"https://{clean_domain}",
            location=location,
            country=country,
            industry=industry,
            normalized_industry=industry.strip().lower() if industry else None,
        )
        self.db.add(company)
        self.db.commit()
        self.db.refresh(company)
        return company

    def resolve_person(
        self,
        discovered: DiscoveredLead,
        company: Company,
    ) -> PersonResolutionResult:
        display_name, norm_name = normalize_person_name(discovered.full_name)
        norm_title, detected_family, detected_seniority = classify_title(discovered.job_title)

        # 1. Strong Identifier: Match by Profile URL
        if discovered.profile_url:
            clean_url = discovered.profile_url.strip()
            stmt_url = select(Person).where(Person.profile_url == clean_url)
            match_by_url = self.db.scalars(stmt_url).first()
            if match_by_url:
                # If same company and URL, it is an exact match
                if match_by_url.company_id == company.id:
                    return PersonResolutionResult(
                        person=match_by_url,
                        status="exact_match",
                        notes="Matched existing record via canonical profile URL",
                    )
                # If profile URL matches but company differs: possible job transition
                return PersonResolutionResult(
                    person=match_by_url,
                    status="possible_match",
                    notes=f"Identical profile URL found under company id {match_by_url.company_id}",
                )

        # 2. Match by Name within the SAME Company
        stmt_comp = select(Person).where(
            Person.company_id == company.id,
            Person.normalized_name == norm_name,
        )
        same_company_matches = list(self.db.scalars(stmt_comp).all())

        if same_company_matches:
            for candidate in same_company_matches:
                # Exact same job title at the same company -> Exact Match
                if candidate.normalized_title == norm_title:
                    return PersonResolutionResult(
                        person=candidate,
                        status="exact_match",
                        notes="Matched existing record via normalized name, company, and title",
                    )
                # Differing title at the same company -> Flag as Possible Match (e.g. promotion/alias)
                return PersonResolutionResult(
                    person=candidate,
                    status="possible_match",
                    notes=f"Same name at company but title differs ('{candidate.job_title}' vs '{discovered.job_title}')",
                )

        # 3. ANTI-MERGE RULE:
        # If a person with the same name exists at a DIFFERENT company, DO NOT MERGE!
        # Always create a brand-new distinct Person record.
        new_person = Person(
            company_id=company.id,
            full_name=display_name,
            normalized_name=norm_name,
            job_title=discovered.job_title.strip(),
            normalized_title=norm_title,
            role_family=detected_family,
            seniority_level=detected_seniority,
            location=discovered.location or company.location,
            country=discovered.country or company.country,
            profile_url=discovered.profile_url,
            email=discovered.email,
            email_status=discovered.email_status or "unavailable",
            is_active=True,
        )
        self.db.add(new_person)
        self.db.commit()
        self.db.refresh(new_person)

        return PersonResolutionResult(
            person=new_person,
            status="new_person",
            notes="New individual entity created; preserved distinct company identity",
        )
