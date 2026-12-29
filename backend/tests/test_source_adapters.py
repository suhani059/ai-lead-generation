import pytest
from backend.app.schemas.query import ParsedQuery
from backend.app.sources.base import BaseSourceAdapter
from backend.app.sources.india_adapter import IndiaSourceAdapter
from backend.app.sources.global_adapter import GlobalSourceAdapter
from backend.app.sources.router import CountryRouter


def test_country_router_resolution():
    router = CountryRouter()

    india_adapters = router.get_adapters("India")
    assert len(india_adapters) >= 1
    assert any(isinstance(a, IndiaSourceAdapter) for a in india_adapters)

    global_adapters = router.get_adapters("Global")
    assert len(global_adapters) >= 1
    assert any(isinstance(a, GlobalSourceAdapter) for a in global_adapters)

    # Unknown country falls back to Global
    fallback_adapters = router.get_adapters("Unknownland")
    assert len(fallback_adapters) >= 1
    assert any(isinstance(a, GlobalSourceAdapter) for a in fallback_adapters)


def test_compliance_url_firewall():
    adapter = IndiaSourceAdapter()

    # Allowed public corporate URLs
    assert adapter.is_url_permitted("https://www.infosys.com/careers/leadership.html") is True
    assert adapter.is_url_permitted("https://tcs.com/corporate-governance") is True
    assert adapter.is_url_permitted("https://company.org/about-us") is True

    # Forbidden walled / scrapers prohibited
    assert adapter.is_url_permitted("https://www.linkedin.com/in/some-profile") is False
    assert adapter.is_url_permitted("https://facebook.com/company/team") is False
    assert adapter.is_url_permitted("https://portal.example.com/login") is False
    assert adapter.is_url_permitted("https://site.com/auth?redirect=true") is False
    assert adapter.is_url_permitted("") is False


def test_india_source_discovery_attaches_evidence():
    adapter = IndiaSourceAdapter()
    query = ParsedQuery(
        role="HR Manager",
        seniority="Manager",
        industry="Technology",
        country="India",
        limit=5,
        raw_query="Find HR Managers in India",
    )

    leads = adapter.discover(query)
    assert len(leads) >= 1

    first_lead = leads[0]
    assert first_lead.is_demo is True
    assert first_lead.company_domain.endswith(".example")
    assert "[FICTIONAL DEMO DATA" in first_lead.extracted_snippet
    assert first_lead.source_url.startswith("https://")
    assert first_lead.source_reliability < 0.7
    assert first_lead.country == "India"


def test_global_source_discovery_attaches_evidence():
    adapter = GlobalSourceAdapter()
    query = ParsedQuery(
        role="People Operations",
        seniority="VP",
        industry=None,
        country="Global",
        limit=2,
        raw_query="Find VP of People Operations",
    )

    leads = adapter.discover(query)
    assert len(leads) >= 1

    first_lead = leads[0]
    assert first_lead.is_demo is True
    assert first_lead.company_domain.endswith(".example")
    assert "People" in first_lead.job_title
    assert "[FICTIONAL DEMO DATA" in first_lead.extracted_snippet
    assert first_lead.source_reliability < 0.7


def test_discovery_respects_limit():
    adapter = IndiaSourceAdapter()
    query = ParsedQuery(
        role="HR",
        country="India",
        limit=1,
        raw_query="Find 1 HR lead",
    )

    leads = adapter.discover(query)
    assert len(leads) <= 1
