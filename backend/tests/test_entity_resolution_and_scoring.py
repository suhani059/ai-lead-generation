import pytest
from datetime import datetime, timezone
from backend.app.sources.base import DiscoveredLead
from backend.app.pipeline.entity_resolution import EntityResolver
from backend.app.pipeline.scoring import ConfidenceScorer


def test_company_domain_first_resolution(db_session):
    resolver = EntityResolver(db_session)

    # First discovery
    c1 = resolver.resolve_company(
        name="Infosys Limited",
        domain="https://www.infosys.com/about",
        location="Bengaluru",
        country="India",
    )
    assert c1.id is not None
    assert c1.normalized_domain == "infosys.com"

    # Second discovery with messy name but same canonical domain
    c2 = resolver.resolve_company(
        name="Infosys Technologies Corp",
        domain="infosys.com",
    )
    # Must resolve to the exact same company
    assert c1.id == c2.id


def test_anti_merge_rule_same_name_different_companies(db_session):
    resolver = EntityResolver(db_session)

    # 1. Company A: Flipkart
    comp_a = resolver.resolve_company(name="Flipkart", domain="flipkart.com")
    # 2. Company B: Amazon
    comp_b = resolver.resolve_company(name="Amazon India", domain="amazon.in")

    lead_a = DiscoveredLead(
        full_name="Rahul Sharma",
        job_title="Software Development Engineer",
        company_name="Flipkart",
        company_domain="flipkart.com",
        source_name="Flipkart Careers",
        source_url="https://flipkart.com/careers/rahul",
        extracted_snippet="Rahul Sharma works as an SDE at Flipkart.",
    )

    lead_b = DiscoveredLead(
        full_name="Rahul Sharma",
        job_title="Software Development Engineer",
        company_name="Amazon India",
        company_domain="amazon.in",
        source_name="Amazon Jobs",
        source_url="https://amazon.jobs/rahul",
        extracted_snippet="Rahul Sharma is a Software Engineer at Amazon India.",
    )

    # Resolve person at Company A
    res_a = resolver.resolve_person(lead_a, comp_a)
    assert res_a.status == "new_person"

    # Resolve person at Company B with the identical name!
    res_b = resolver.resolve_person(lead_b, comp_b)
    assert res_b.status == "new_person"

    # CRITICAL INVARIANT: Never merge two people only because their names match!
    assert res_a.person.id != res_b.person.id
    assert res_a.person.company_id == comp_a.id
    assert res_b.person.company_id == comp_b.id


def test_person_possible_match_on_title_variance_at_same_company(db_session):
    resolver = EntityResolver(db_session)
    company = resolver.resolve_company(name="Paytm", domain="paytm.com")

    # Initial lead
    lead_v1 = DiscoveredLead(
        full_name="Amitabh Kant",
        job_title="HR Lead",
        company_name="Paytm",
        company_domain="paytm.com",
        source_name="Paytm Directory",
        source_url="https://paytm.com/team/amitabh",
        extracted_snippet="Amitabh Kant serves as HR Lead.",
    )
    res_v1 = resolver.resolve_person(lead_v1, company)
    assert res_v1.status == "new_person"

    # Subsequent discovery at same company with slightly changed title
    lead_v2 = DiscoveredLead(
        full_name="Amitabh Kant",
        job_title="Senior HR Director",
        company_name="Paytm",
        company_domain="paytm.com",
        source_name="Paytm Newsroom",
        source_url="https://paytm.com/news/amitabh",
        extracted_snippet="Amitabh Kant has been appointed Senior HR Director.",
    )
    res_v2 = resolver.resolve_person(lead_v2, company)
    # Must flag as possible match, not blind merge
    assert res_v2.status == "possible_match"
    assert res_v2.person.id == res_v1.person.id


def test_confidence_scorer_deduplicates_syndicated_copies():
    # 3 citations that are copies of the EXACT SAME text snippet
    identical_snippet = "John Doe was appointed VP of Engineering at Acme Corp."
    syndicated_sources = [
        {"url": "https://source1.com/news", "reliability": 0.8, "snippet": identical_snippet},
        {"url": "https://source2.com/news", "reliability": 0.8, "snippet": identical_snippet},
        {"url": "https://source3.com/news", "reliability": 0.8, "snippet": identical_snippet},
    ]

    breakdown_copies = ConfidenceScorer.calculate_score(
        queried_role="VP of Engineering",
        lead_title="VP of Engineering",
        sources=syndicated_sources,
    )
    # Rule: Copies of the same information must NOT count as independent sources!
    assert breakdown_copies.independent_sources_count == 1

    # Now compare with 3 TRULY independent sources with distinct snippets
    independent_sources = [
        {"url": "https://acme.com/team", "reliability": 0.95, "snippet": "John Doe, VP of Engineering at Acme."},
        {"url": "https://techcrunch.com/article", "reliability": 0.85, "snippet": "Acme hires John Doe to lead engineering."},
        {"url": "https://reuters.com/news", "reliability": 0.90, "snippet": "John Doe announced as executive tech lead."},
    ]
    breakdown_independent = ConfidenceScorer.calculate_score(
        queried_role="VP of Engineering",
        lead_title="VP of Engineering",
        sources=independent_sources,
    )
    assert breakdown_independent.independent_sources_count == 3
    assert breakdown_independent.overall_score > breakdown_copies.overall_score


def test_confidence_scorer_conflict_penalty():
    sources = [
        {"url": "https://example.com/source", "reliability": 0.85, "snippet": "Some valid snippet here."}
    ]
    score_clean = ConfidenceScorer.calculate_score("HR Manager", "HR Manager", sources, has_conflict=False)
    score_conflict = ConfidenceScorer.calculate_score("HR Manager", "HR Manager", sources, has_conflict=True)

    assert score_conflict.conflict_penalty > 0.0
    assert score_conflict.overall_score < score_clean.overall_score
    assert "penalty applied" in score_conflict.explanation
