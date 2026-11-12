from unittest.mock import patch, MagicMock
from starlette.testclient import TestClient
import httpx

from backend.app.schemas.query import ParsedQuery
from backend.app.schemas.provider import ProviderQuota
from backend.app.sources.hunter_adapter import HunterSourceAdapter
from backend.app.sources.apollo_adapter import ApolloSourceAdapter
from backend.app.sources.provider_router import ProviderFallbackRouter
from backend.app.main import app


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
    assert adapter.quota.remaining_credits == 23  # 24 from header - 1 used
    assert adapter.quota.can_call is True


def test_hunter_429_exhausts_quota_and_falls_back_to_apollo():
    """Verify that when Hunter hits HTTP 429, it is marked exhausted and Apollo is called."""
    hunter = HunterSourceAdapter(api_key="test_hunter_key")
    apollo = ApolloSourceAdapter(api_key="test_apollo_key")
    router = ProviderFallbackRouter(hunter_adapter=hunter, apollo_adapter=apollo)

    # Mock Hunter returning HTTP 429 (rate limit or quota exhausted)
    mock_hunter_res = MagicMock()
    mock_hunter_res.status_code = 429
    mock_hunter_res.headers = {}
    mock_hunter_res.text = "Quota Exceeded"

    # Mock Apollo returning 200 with leads
    mock_apollo_res = MagicMock()
    mock_apollo_res.status_code = 200
    mock_apollo_res.headers = {"X-RateLimit-Remaining": "99"}
    mock_apollo_res.json.return_value = {
        "people": [
            {
                "name": "Sarah Jenkins",
                "title": "VP of People",
                "organization": {"name": "Stripe", "primary_domain": "stripe.com"},
                "email": "sarah@stripe.com",
                "email_status": "verified",
                "country": "United States",
            }
        ]
    }

    query = ParsedQuery(
        raw_query="Find VP of People at Stripe",
        role="VP of People",
        role_family="Human Resources",
        seniority="VP",
        company="stripe.com",
        country="Global",
        limit=5,
    )

    with patch.object(httpx.Client, "get", return_value=mock_hunter_res):
        with patch.object(httpx.Client, "post", return_value=mock_apollo_res):
            leads, provider_used = router.discover(query)

    # 1. Hunter should be marked exhausted
    assert hunter.quota.is_exhausted is True
    assert hunter.quota.can_call is False

    # 2. Leads should have been retrieved from Apollo fallback
    assert len(leads) == 1
    assert leads[0].full_name == "Sarah Jenkins"
    assert "Apollo.io" in provider_used


def test_exhausted_provider_is_never_called_again():
    """Strict Enforcement of Requirement 6: never call a provider whose quota is exhausted."""
    hunter = HunterSourceAdapter(api_key="test_hunter_key")
    hunter.quota.mark_exhausted("Prior quota limit reached")

    apollo = ApolloSourceAdapter(api_key="test_apollo_key")
    router = ProviderFallbackRouter(hunter_adapter=hunter, apollo_adapter=apollo)

    query = ParsedQuery(
        raw_query="Find Engineers",
        role="Engineer",
        role_family="Engineering",
        seniority="Senior",
        country="India",
        limit=5,
    )

    with patch.object(httpx.Client, "get") as mock_hunter_get:
        with patch.object(httpx.Client, "post") as mock_apollo_post:
            mock_apollo_post.return_value.status_code = 200
            mock_apollo_post.return_value.headers = {}
            mock_apollo_post.return_value.json.return_value = {"people": []}

            router.discover(query)

            # Hunter GET was NEVER called because quota.can_call was False!
            mock_hunter_get.assert_not_called()


def test_all_providers_exhausted_gracefully_uses_public_directory():
    """Verify Requirement 11: When all commercial APIs are exhausted, fallback to public directories."""
    hunter = HunterSourceAdapter(api_key="test_hunter_key")
    hunter.quota.mark_exhausted("Hunter exhausted")

    apollo = ApolloSourceAdapter(api_key="test_apollo_key")
    apollo.quota.mark_exhausted("Apollo exhausted")

    router = ProviderFallbackRouter(hunter_adapter=hunter, apollo_adapter=apollo)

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
    assert "Fallback" in provider_used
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
    # Guarantee no secret keys are in the API response!
    assert "api_key" not in data["hunter"]
    assert "api_key" not in data["apollo"]
