from datetime import datetime, timezone, timedelta
from unittest.mock import patch, MagicMock
from starlette.testclient import TestClient
import httpx

from backend.app.schemas.query import ParsedQuery
from backend.app.schemas.provider import ProviderQuota
from backend.app.services.provider_quota_service import ProviderQuotaService
from backend.app.sources.hunter_adapter import HunterSourceAdapter
from backend.app.sources.apollo_adapter import ApolloSourceAdapter
from backend.app.sources.provider_router import ProviderFallbackRouter


def test_hunter_adapter_parses_real_lead_and_updates_quota():
    """Verify HunterSourceAdapter parses leads and updates quota headers."""
    adapter = HunterSourceAdapter(api_key="test_hunter_key")

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.headers = {"X-RateLimit-Remaining": "24"}
    mock_response.json.return_value = {
        "data": {
            "domain": "stripe.com",
            "organization": "Stripe, Inc.",
            "emails": [
                {
                    "value": "patrick@stripe.com",
                    "confidence": 95,
                    "first_name": "Patrick",
                    "last_name": "Collison",
                    "position": "Chief Executive Officer",
                    "verification": {"status": "valid"},
                    "sources": [{"uri": "https://stripe.com/about"}],
                }
            ],
        }
    }

    query = ParsedQuery(
        raw_query="Find CEO at Stripe",
        role="CEO",
        role_family="Executive",
        seniority="C-Level",
        company="stripe.com",
        country="Global",
        limit=5,
    )

    with patch.object(httpx.Client, "get", return_value=mock_response):
        leads = adapter.discover(query)

    assert len(leads) == 1
    assert leads[0].full_name == "Patrick Collison"
    assert leads[0].job_title == "Chief Executive Officer"
    assert leads[0].company_name == "Stripe, Inc."
    assert leads[0].company_domain == "stripe.com"
    assert leads[0].email == "patrick@stripe.com"
    assert leads[0].email_status == "verified"
    assert leads[0].is_demo is False
    assert adapter.quota.remaining_credits == 23
    assert adapter.quota.can_call is True


def test_hunter_general_search_uses_discover_endpoint():
    """General searches without a company must query /v2/discover instead of hardcoding infosys.com/stripe.com."""
    adapter = HunterSourceAdapter(api_key="test_hunter_key")

    mock_discover_res = MagicMock()
    mock_discover_res.status_code = 200
    mock_discover_res.json.return_value = {
        "data": [
            {"domain": "freshworks.com", "organization": "Freshworks"},
        ]
    }

    mock_domain_res = MagicMock()
    mock_domain_res.status_code = 200
    mock_domain_res.headers = {"X-RateLimit-Remaining": "10"}
    mock_domain_res.json.return_value = {
        "data": {
            "domain": "freshworks.com",
            "organization": "Freshworks",
            "emails": [
                {
                    "value": "hr@freshworks.com",
                    "confidence": 75,
                    "first_name": "Anita",
                    "last_name": "Rao",
                    "position": "HR Manager",
                }
            ],
        }
    }

    query = ParsedQuery(
        raw_query="Find HR Managers at technology companies in India",
        role="HR Manager",
        role_family="Human Resources",
        seniority="Manager",
        industry="Technology",
        country="India",
        limit=5,
    )

    with patch.object(httpx.Client, "post", return_value=mock_discover_res) as mock_post:
        with patch.object(httpx.Client, "get", return_value=mock_domain_res) as mock_get:
            leads = adapter.discover(query)

    mock_post.assert_called_once()
    assert "/discover" in mock_post.call_args.args[0]
    mock_get.assert_called_once()
    assert mock_get.call_args.kwargs["params"]["domain"] == "freshworks.com"
    assert len(leads) == 1
    assert leads[0].company_domain == "freshworks.com"
    # Confidence 75 without valid verification is labelled inferred
    assert leads[0].email_status == "inferred"


def test_hunter_429_persists_exhaustion_across_requests(db_session):
    """
    Verify Requirement 6 & Issue 4:
    When Hunter hits HTTP 429 on Request 1, exhaustion is persisted to provider_quotas.
    Request 2 (brand-new ProviderFallbackRouter(db=db_session)) must skip Hunter with ZERO GET calls.
    """
    hunter1 = HunterSourceAdapter(api_key="test_hunter_key")
    apollo1 = ApolloSourceAdapter(api_key="test_apollo_key")
    router1 = ProviderFallbackRouter(db=db_session, hunter_adapter=hunter1, apollo_adapter=apollo1)

    mock_hunter_res = MagicMock()
    mock_hunter_res.status_code = 429
    mock_hunter_res.headers = {}

    mock_apollo_res = MagicMock()
    mock_apollo_res.status_code = 200
    mock_apollo_res.headers = {"X-RateLimit-Remaining": "99"}
    mock_apollo_res.json.return_value = {
        "people": [
            {
                "name": "Sample Executive",
                "title": "VP of People",
                "organization": {"name": "Example Corp", "primary_domain": "examplecorp.com"},
                "email": "exec@examplecorp.com",
                "email_status": "verified",
                "country": "United States",
            }
        ]
    }

    query = ParsedQuery(
        raw_query="Find VP of People at Example Corp",
        role="VP of People",
        role_family="Human Resources",
        seniority="VP",
        company="examplecorp.com",
        country="Global",
        limit=5,
    )

    # Request 1: Hunter hits 429 -> persisted to DB -> fails over to Apollo
    with patch.object(httpx.Client, "get", return_value=mock_hunter_res):
        with patch.object(httpx.Client, "post", return_value=mock_apollo_res):
            leads1, provider1 = router1.discover(query)

    assert len(leads1) == 1
    assert "Apollo.io" in provider1

    # Request 2: Brand new adapters & router synced from DB
    hunter2 = HunterSourceAdapter(api_key="test_hunter_key")
    apollo2 = ApolloSourceAdapter(api_key="test_apollo_key")
    router2 = ProviderFallbackRouter(db=db_session, hunter_adapter=hunter2, apollo_adapter=apollo2)

    with patch.object(httpx.Client, "get") as mock_hunter_get_req2:
        with patch.object(httpx.Client, "post", return_value=mock_apollo_res) as mock_apollo_post_req2:
            leads2, provider2 = router2.discover(query)

    mock_hunter_get_req2.assert_not_called()
    mock_apollo_post_req2.assert_called_once()
    assert len(leads2) == 1
    assert "Apollo.io" in provider2


def test_all_providers_exhausted_gracefully_uses_demo_fallback(db_session):
    """When all commercial APIs are exhausted, return clearly labelled fictional demo fallback."""
    hunter = HunterSourceAdapter(api_key="test_hunter_key")
    hunter.quota.mark_exhausted("Hunter exhausted")

    apollo = ApolloSourceAdapter(api_key="test_apollo_key")
    apollo.quota.mark_exhausted("Apollo exhausted")

    router = ProviderFallbackRouter(db=db_session, hunter_adapter=hunter, apollo_adapter=apollo)
    router._save_quota(hunter)
    router._save_quota(apollo)

    query = ParsedQuery(
        raw_query="Find HR Managers in India",
        role="HR Manager",
        role_family="Human Resources",
        seniority="Manager",
        country="India",
        limit=5,
    )

    leads, provider_used = router.discover(query)

    assert len(leads) > 0
    assert all(lead.is_demo is True for lead in leads)
    assert "Demo Fallback" in provider_used
    assert hunter.quota.can_call is False
    assert apollo.quota.can_call is False


def test_get_providers_status_endpoint(client: TestClient):
    """Verify GET /api/providers/status reports quotas without exposing API keys."""
    res = client.get("/api/providers/status")
    assert res.status_code == 200
    data = res.json()
    assert "hunter" in data
    assert "apollo" in data
    assert "is_active" in data["hunter"]
    assert "is_exhausted" in data["hunter"]
    assert "api_key" not in data["hunter"]
    assert "api_key" not in data["apollo"]


def test_http_429_sets_short_cooldown_and_recovers_after_reset(db_session):
    """HTTP 429 sets a short cooldown reset_date and auto-recovers once cooldown passes."""
    hunter = HunterSourceAdapter(api_key="test_hunter_key")
    svc = ProviderQuotaService(db_session)

    mock_429 = MagicMock()
    mock_429.status_code = 429
    mock_429.headers = {"Retry-After": "45"}

    query = ParsedQuery(
        raw_query="Find CEO at Stripe",
        role="CEO",
        company="stripe.com",
        country="Global",
        limit=5,
    )

    with patch.object(httpx.Client, "get", return_value=mock_429):
        hunter.discover(query)

    assert hunter.quota.is_exhausted is True
    assert hunter.quota.reset_date is not None
    now = datetime.now(timezone.utc)
    # Cooldown should be ~45 seconds (definitely under 5 minutes, not permanent)
    assert timedelta(seconds=10) <= (hunter.quota.reset_date - now) <= timedelta(minutes=5)
    assert hunter.quota.can_call is False

    svc.save(hunter.quota)

    # Simulate cooldown expiry in DB
    from backend.app.models.provider_quota import ProviderQuotaRecord
    from sqlalchemy import select
    rec = db_session.scalars(select(ProviderQuotaRecord).where(ProviderQuotaRecord.provider_name == "Hunter.io")).first()
    rec.reset_date = datetime.now(timezone.utc) - timedelta(seconds=5)
    db_session.commit()

    hunter_after = HunterSourceAdapter(api_key="test_hunter_key")
    synced = svc.get_or_sync(hunter_after.quota)
    assert synced.is_exhausted is False
    assert synced.can_call is True


def test_used_up_credits_sets_renewal_reset_date_and_recovers(db_session):
    """Exhausting remaining credits sets a monthly renewal reset_date and unlocks after renewal."""
    quota = ProviderQuota(provider_name="Hunter.io", is_active=True, remaining_credits=1)
    quota.record_usage(credits_spent=1, renewal_days=30)

    assert quota.remaining_credits == 0
    assert quota.is_exhausted is True
    assert quota.reset_date is not None
    assert (quota.reset_date - datetime.now(timezone.utc)) >= timedelta(days=29)
    assert quota.can_call is False

    svc = ProviderQuotaService(db_session)
    svc.save(quota)

    # Fast-forward past renewal date
    from backend.app.models.provider_quota import ProviderQuotaRecord
    from sqlalchemy import select
    rec = db_session.scalars(select(ProviderQuotaRecord).where(ProviderQuotaRecord.provider_name == "Hunter.io")).first()
    rec.reset_date = datetime.now(timezone.utc) - timedelta(seconds=1)
    db_session.commit()

    fresh = ProviderQuota(provider_name="Hunter.io", is_active=True)
    synced = svc.get_or_sync(fresh)
    assert synced.is_exhausted is False
    assert synced.remaining_credits is None
    assert synced.can_call is True
