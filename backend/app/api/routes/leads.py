from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import select, desc

from backend.app.core.database import get_db
from backend.app.models.person import Person
from backend.app.models.search import SearchResult
from backend.app.schemas.search import LeadSearchResult, SourceEvidenceItem
from backend.app.schemas.scoring import ConfidenceBreakdown
from backend.app.pipeline.scoring import ConfidenceScorer

router = APIRouter(prefix="/leads", tags=["Leads"])


@router.get("", response_model=List[LeadSearchResult])
def list_leads(
    q: Optional[str] = Query(None, description="Search by name, title, or company"),
    country: Optional[str] = Query(None, description="Filter by country"),
    role_family: Optional[str] = Query(None, description="Filter by role family (e.g. Human Resources)"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """
    Search and filter discovered leads with evidence, confidence score, and verification labels.
    """
    stmt = select(Person).where(Person.is_active == True)

    if country:
        stmt = stmt.where(Person.country.ilike(f"%{country}%"))
    if role_family:
        stmt = stmt.where(Person.role_family == role_family)
    if q:
        search_filter = f"%{q.strip().lower()}%"
        stmt = stmt.where(
            (Person.normalized_name.ilike(search_filter))
            | (Person.normalized_title.ilike(search_filter))
        )

    stmt = stmt.offset(skip).limit(limit)
    people = list(db.scalars(stmt).all())

    results: List[LeadSearchResult] = []
    for person in people:
        company = person.company
        evidence_items = [
            SourceEvidenceItem(
                source_name=ev.source.name if ev.source else "Public Web Source",
                source_url=ev.source_url,
                snippet=ev.extracted_snippet,
                confidence_label=ev.confidence_label,
                observed_at=ev.created_at,
            )
            for ev in person.evidence
        ]

        # Get latest confidence breakdown if available, or compute on the fly
        stmt_sr = (
            select(SearchResult)
            .where(SearchResult.person_id == person.id)
            .order_by(desc(SearchResult.created_at))
        )
        sr = db.scalars(stmt_sr).first()

        breakdown_obj = None
        confidence_val = 0.70
        if sr and sr.confidence_breakdown:
            try:
                breakdown_obj = ConfidenceBreakdown(**sr.confidence_breakdown)
                confidence_val = sr.confidence_score
            except Exception:
                pass
        else:
            all_s = [
                {
                    "url": e.source_url,
                    "snippet": e.snippet,
                    "reliability": 0.85,
                    "observed_at": e.observed_at,
                }
                for e in evidence_items
            ]
            breakdown_obj = ConfidenceScorer.calculate_score(
                person.job_title, person.job_title, all_s
            )
            confidence_val = breakdown_obj.overall_score

        field_labels = {
            "full_name": "verified",
            "job_title": "verified",
            "company_name": "verified",
            "company_domain": "verified",
            "email": person.email_status,
            "location": "inferred" if person.location else "unavailable",
        }

        results.append(
            LeadSearchResult(
                id=person.id,
                full_name=person.full_name,
                job_title=person.job_title,
                company_name=company.name if company else "Unknown",
                company_domain=company.domain if company else "",
                company_website=company.website if company else None,
                industry=company.industry if company else None,
                location=person.location or (company.location if company else None),
                country=person.country or (company.country if company else None),
                public_profile_url=person.profile_url,
                email=person.email,
                email_status=person.email_status,
                confidence_score=confidence_val,
                confidence_breakdown=breakdown_obj,
                sources=evidence_items,
                last_observed=evidence_items[0].observed_at if evidence_items else person.updated_at,
                field_labels=field_labels,
            )
        )

    # Sort descending by confidence score
    results.sort(key=lambda x: x.confidence_score, reverse=True)
    return results


@router.get("/{person_id}", response_model=LeadSearchResult)
def get_lead_detail(
    person_id: int,
    db: Session = Depends(get_db),
):
    """
    Retrieve single lead with full evidence snippets, field status labels, and confidence breakdown.
    """
    person = db.get(Person, person_id)
    if not person or not person.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Lead with id {person_id} not found",
        )

    company = person.company
    evidence_items = [
        SourceEvidenceItem(
            source_name=ev.source.name if ev.source else "Public Web Source",
            source_url=ev.source_url,
            snippet=ev.extracted_snippet,
            confidence_label=ev.confidence_label,
            observed_at=ev.created_at,
        )
        for ev in person.evidence
    ]

    stmt_sr = (
        select(SearchResult)
        .where(SearchResult.person_id == person.id)
        .order_by(desc(SearchResult.created_at))
    )
    sr = db.scalars(stmt_sr).first()

    breakdown_obj = None
    confidence_val = 0.70
    if sr and sr.confidence_breakdown:
        try:
            breakdown_obj = ConfidenceBreakdown(**sr.confidence_breakdown)
            confidence_val = sr.confidence_score
        except Exception:
            pass
    else:
        all_s = [
            {
                "url": e.source_url,
                "snippet": e.snippet,
                "reliability": 0.85,
                "observed_at": e.observed_at,
            }
            for e in evidence_items
        ]
        breakdown_obj = ConfidenceScorer.calculate_score(
            person.job_title, person.job_title, all_s
        )
        confidence_val = breakdown_obj.overall_score

    field_labels = {
        "full_name": "verified",
        "job_title": "verified",
        "company_name": "verified",
        "company_domain": "verified",
        "email": person.email_status,
        "location": "inferred" if person.location else "unavailable",
    }

    return LeadSearchResult(
        id=person.id,
        full_name=person.full_name,
        job_title=person.job_title,
        company_name=company.name if company else "Unknown",
        company_domain=company.domain if company else "",
        company_website=company.website if company else None,
        industry=company.industry if company else None,
        location=person.location or (company.location if company else None),
        country=person.country or (company.country if company else None),
        public_profile_url=person.profile_url,
        email=person.email,
        email_status=person.email_status,
        confidence_score=confidence_val,
        confidence_breakdown=breakdown_obj,
        sources=evidence_items,
        last_observed=evidence_items[0].observed_at if evidence_items else person.updated_at,
        field_labels=field_labels,
    )
