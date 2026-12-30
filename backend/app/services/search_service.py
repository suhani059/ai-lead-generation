import logging
from datetime import datetime, timezone, timedelta
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import select, desc

from backend.app.models.search import SearchJob, SearchResult
from backend.app.models.person import Person
from backend.app.models.company import Company
from backend.app.models.source import PersonSource, Source
from backend.app.schemas.search import (
    SearchJobStatus,
    LeadSearchResult,
    SearchDetailResponse,
    SourceEvidenceItem,
)
from backend.app.schemas.scoring import ConfidenceBreakdown
from backend.app.pipeline.query_parser import LLMQueryParser
from backend.app.sources.provider_router import ProviderFallbackRouter
from backend.app.pipeline.entity_resolution import EntityResolver
from backend.app.pipeline.scoring import ConfidenceScorer
from backend.app.repositories.source_repo import SourceRepository

logger = logging.getLogger(__name__)
CACHE_FRESHNESS_HOURS = 24


class SearchService:
    def __init__(self, db: Session, router: ProviderFallbackRouter = None):
        self.db = db
        self.parser = LLMQueryParser()
        self.router = router or ProviderFallbackRouter(db=db)
        self.resolver = EntityResolver(db)
        self.source_repo = SourceRepository(db)

    @staticmethod
    def normalize_query_string(query: str) -> str:
        return " ".join(query.lower().strip().split())

    def create_or_get_cached_search(self, query_text: str) -> SearchJob:
        norm_query = self.normalize_query_string(query_text)
        now = datetime.now(timezone.utc)
        freshness_threshold = now - timedelta(hours=CACHE_FRESHNESS_HOURS)

        # 1. Check for valid cached completed search within freshness window
        stmt_cache = (
            select(SearchJob)
            .where(
                SearchJob.normalized_query == norm_query,
                SearchJob.status == "completed",
                SearchJob.completed_at >= freshness_threshold,
            )
            .order_by(desc(SearchJob.completed_at))
        )
        cached_job = self.db.scalars(stmt_cache).first()

        if cached_job:
            # Clone results into a fast cache-hit job
            new_job = SearchJob(
                query_text=query_text.strip(),
                normalized_query=norm_query,
                status="completed",
                country=cached_job.country,
                leads_count=cached_job.leads_count,
                is_cached=True,
                completed_at=now,
            )
            self.db.add(new_job)
            self.db.commit()
            self.db.refresh(new_job)

            # Copy result associations
            for prev_res in cached_job.results:
                cloned_res = SearchResult(
                    search_id=new_job.id,
                    person_id=prev_res.person_id,
                    confidence_score=prev_res.confidence_score,
                    confidence_breakdown=prev_res.confidence_breakdown,
                )
                self.db.add(cloned_res)
            self.db.commit()
            return new_job

        # 2. Cache miss: create new pending job
        job = SearchJob(
            query_text=query_text.strip(),
            normalized_query=norm_query,
            status="pending",
            is_cached=False,
        )
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def execute_pipeline(self, search_id: int) -> SearchJob:
        job = self.db.get(SearchJob, search_id)
        if not job or job.status == "completed":
            return job

        job.status = "processing"
        self.db.commit()

        try:
            # Step 1: Parse Query
            parsed_query = self.parser.parse(job.query_text)
            job.country = parsed_query.country
            logger.info(
                "Search job %d parsed via %s (country=%s, role=%s)",
                search_id,
                self.parser.last_parser_used,
                parsed_query.country,
                parsed_query.role,
            )

            # Step 2: Discover Leads via Provider Fallback Orchestrator (Hunter -> Apollo -> Fallback)
            discovered_leads, active_provider = self.router.discover(parsed_query)
            discovered_leads = discovered_leads[: parsed_query.limit]

            # Step 4: Entity Resolution, Evidence Lineage & Confidence Scoring
            results_count = 0
            for lead_data in discovered_leads:
                # Resolve Company (Domain-First)
                company = self.resolver.resolve_company(
                    name=lead_data.company_name,
                    domain=lead_data.company_domain,
                    website=lead_data.company_website,
                    location=lead_data.location,
                    country=lead_data.country,
                )

                # Resolve Person (Strong Identifiers & Anti-Merge)
                resolution = self.resolver.resolve_person(lead_data, company)
                person = resolution.person

                # Attach Evidence (Never label demo records as verified)
                source_type = "demo_fallback" if lead_data.is_demo else "public_directory"
                evidence_label = (
                    "inferred"
                    if (lead_data.is_demo or lead_data.source_reliability < 0.9)
                    else "verified"
                )
                source = self.source_repo.get_or_create(
                    name=lead_data.source_name,
                    source_type=source_type,
                    base_url=lead_data.source_url,
                    reliability_score=lead_data.source_reliability,
                )
                self.source_repo.add_person_evidence(
                    person_id=person.id,
                    source_id=source.id,
                    source_url=lead_data.source_url,
                    extracted_snippet=lead_data.extracted_snippet,
                    confidence_label=evidence_label,
                )

                # Gather all person sources for multi-source corroboration
                all_sources = []
                for ev in person.evidence:
                    all_sources.append({
                        "url": ev.source_url,
                        "snippet": ev.extracted_snippet,
                        "reliability": ev.source.reliability_score if ev.source else 0.8,
                        "observed_at": ev.created_at,
                    })

                has_conflict = resolution.status == "possible_match"
                breakdown = ConfidenceScorer.calculate_score(
                    queried_role=parsed_query.role,
                    lead_title=person.job_title,
                    sources=all_sources,
                    has_conflict=has_conflict,
                )

                search_res = SearchResult(
                    search_id=job.id,
                    person_id=person.id,
                    confidence_score=breakdown.overall_score,
                    confidence_breakdown=breakdown.model_dump(),
                )
                self.db.add(search_res)
                results_count += 1

            job.status = "completed"
            job.leads_count = results_count
            job.completed_at = datetime.now(timezone.utc)
            self.db.commit()
            self.db.refresh(job)
            return job

        except Exception as e:
            logger.exception("Pipeline execution failed for search %d: %s", search_id, e)
            job.status = "failed"
            job.error_message = str(e)
            self.db.commit()
            return job

    def get_search_detail(self, search_id: int) -> Optional[SearchDetailResponse]:
        job = self.db.get(SearchJob, search_id)
        if not job:
            return None

        leads: List[LeadSearchResult] = []
        for res in job.results:
            person = res.person
            if not person or not person.is_active:
                continue

            company = person.company
            evidence_items = []
            for ev in person.evidence:
                evidence_items.append(
                    SourceEvidenceItem(
                        source_name=ev.source.name if ev.source else "Public Source",
                        source_url=ev.source_url,
                        snippet=ev.extracted_snippet,
                        confidence_label=ev.confidence_label,
                        observed_at=ev.created_at,
                    )
                )

            breakdown_obj = None
            if res.confidence_breakdown:
                try:
                    breakdown_obj = ConfidenceBreakdown(**res.confidence_breakdown)
                except Exception:
                    pass

            # Derive field_labels strictly from actual evidence (not merely non-demo status)
            verified_non_demo_evidence = [
                ev
                for ev in person.evidence
                if ev.confidence_label == "verified"
                and ev.source is not None
                and ev.source.source_type != "demo_fallback"
                and ev.source.reliability_score >= 0.9
                and bool((ev.extracted_snippet or "").strip())
            ]
            has_any_evidence = len(person.evidence) > 0
            has_verified_evidence = len(verified_non_demo_evidence) > 0
            has_conflict = bool(breakdown_obj and breakdown_obj.conflict_penalty > 0)

            def _snippet_supports(text: Optional[str]) -> bool:
                if not text:
                    return False
                needle = text.strip().lower()
                return any(
                    needle in (ev.extracted_snippet or "").lower()
                    or needle in (ev.source_url or "").lower()
                    for ev in verified_non_demo_evidence
                )

            if not has_any_evidence:
                name_label = "unavailable" if not person.full_name else "inferred"
                title_label = "unavailable" if not person.job_title else "inferred"
                company_label = "unavailable"
                domain_label = "unavailable"
            elif has_verified_evidence:
                name_label = "verified" if _snippet_supports(person.full_name) or person.profile_url else "inferred"
                if has_conflict:
                    title_label = "conflict"
                else:
                    title_label = "verified" if _snippet_supports(person.job_title) else "inferred"
                company_label = (
                    "verified"
                    if (company and (_snippet_supports(company.name) or _snippet_supports(company.normalized_domain)))
                    else "inferred"
                )
                domain_label = (
                    "verified"
                    if (company and company.normalized_domain and _snippet_supports(company.normalized_domain))
                    else "inferred"
                )
            else:
                name_label = "inferred"
                title_label = "conflict" if has_conflict else "inferred"
                company_label = "inferred" if company else "unavailable"
                domain_label = "inferred" if (company and company.normalized_domain) else "unavailable"

            field_labels = {
                "full_name": name_label,
                "job_title": title_label,
                "company_name": company_label,
                "company_domain": domain_label,
                "email": person.email_status,
                "location": "inferred" if person.location else "unavailable",
            }

            last_obs = (
                evidence_items[0].observed_at
                if evidence_items
                else person.updated_at
            )

            leads.append(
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
                    confidence_score=res.confidence_score,
                    confidence_breakdown=breakdown_obj,
                    sources=evidence_items,
                    last_observed=last_obs,
                    field_labels=field_labels,
                )
            )

        # Sort leads descending by confidence score
        leads.sort(key=lambda x: x.confidence_score, reverse=True)

        return SearchDetailResponse(
            job=SearchJobStatus.model_validate(job),
            leads=leads,
        )
