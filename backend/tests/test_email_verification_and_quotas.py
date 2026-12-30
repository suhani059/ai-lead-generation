from unittest.mock import patch, MagicMock
import dns.resolver
import pytest
from starlette.testclient import TestClient

from backend.app.core.rate_limiter import SlidingWindowRateLimiter


def test_on_demand_email_verification_and_caching(client: TestClient):
    # 1. Create company and person
    c_res = client.post("/api/companies", json={"name": "Wipro", "domain": "wipro.com"})
    company_id = c_res.json()["id"]

    p_res = client.post(
        "/api/people",
        json={
            "company_id": company_id,
            "full_name": "Ananya Roy",
            "job_title": "Head of People Operations",
            "email_status": "unavailable",
        },
    )
    person_id = p_res.json()["id"]

    mock_mx = MagicMock()
    mock_mx.exchange = "mx1.wipro.com."

    # 2. Perform on-demand dnspython MX check (First Check - Cache Miss)
    with patch("dns.resolver.resolve", return_value=[mock_mx]):
        verify_res = client.post("/api/email/verify", json={"person_id": person_id})

    assert verify_res.status_code == 200
    v_data = verify_res.json()
    assert v_data["person_id"] == person_id
    assert v_data["email"] == "ananya.roy@wipro.com"
    # Guessed pattern + MX check must NEVER be labelled "verified"
    assert v_data["email_status"] == "inferred"
    assert v_data["mx_valid"] is True
    assert v_data["is_cached"] is False
    assert v_data["provider"] == "dnspython-MX"
    assert v_data["details"]["status_note"] == "domain accepts mail, mailbox unconfirmed"
    assert v_data["details"]["mailbox_confirmed"] is False

    # Verify person record was updated honestly in database
    get_p = client.get(f"/api/people/{person_id}")
    assert get_p.json()["email_status"] == "inferred"
    assert get_p.json()["email"] == "ananya.roy@wipro.com"

    # 3. Perform on-demand check again (Second Check - 30-Day Cache Hit)
    cache_verify_res = client.post("/api/email/verify", json={"person_id": person_id})
    assert cache_verify_res.status_code == 200
    cache_data = cache_verify_res.json()
    assert cache_data["is_cached"] is True
    assert cache_data["email_status"] == "inferred"


def test_email_verification_nonexistent_domain(client: TestClient):
    c_res = client.post(
        "/api/companies",
        json={"name": "FakeCorp", "domain": "thisdomainsurelydoesnotexist99999.xyz"},
    )
    company_id = c_res.json()["id"]

    p_res = client.post(
        "/api/people",
        json={
            "company_id": company_id,
            "full_name": "Test User",
            "job_title": "Tester",
        },
    )
    person_id = p_res.json()["id"]

    with patch("dns.resolver.resolve", side_effect=dns.resolver.NXDOMAIN()):
        verify_res = client.post("/api/email/verify", json={"person_id": person_id})

    assert verify_res.status_code == 200
    data = verify_res.json()
    assert data["mx_valid"] is False
    assert data["email_status"] == "unavailable"
    assert data["details"]["status_note"] == "no MX records found for domain"


def test_explicit_email_check_does_not_overwrite_person_email(client: TestClient):
    """A user-supplied email address in /api/email/verify must NEVER overwrite person.email."""
    c_res = client.post("/api/companies", json={"name": "Acme Corp", "domain": "acme-corp.example"})
    company_id = c_res.json()["id"]

    p_res = client.post(
        "/api/people",
        json={
            "company_id": company_id,
            "full_name": "Jane Smith",
            "job_title": "Engineering Manager",
            "email": "jane.smith@acme-corp.example",
            "email_status": "verified",
        },
    )
    person_id = p_res.json()["id"]

    mock_mx = MagicMock()
    mock_mx.exchange = "aspmx.l.google.com."

    with patch("dns.resolver.resolve", return_value=[mock_mx]):
        verify_res = client.post(
            "/api/email/verify",
            json={"person_id": person_id, "email": "arbitrary-user-guess@gmail.com"},
        )

    assert verify_res.status_code == 200
    v_data = verify_res.json()
    assert v_data["email"] == "arbitrary-user-guess@gmail.com"
    assert v_data["details"]["explicit_address_only"] is True

    # Database Person record must remain untouched!
    person_after = client.get(f"/api/people/{person_id}").json()
    assert person_after["email"] == "jane.smith@acme-corp.example"
    assert person_after["email_status"] == "verified"


def test_explicit_email_check_not_returned_by_subsequent_normal_check(client: TestClient):
    """An explicit-address audit record cached under person_id must be ignored by normal checks."""
    c_res = client.post("/api/companies", json={"name": "Wipro", "domain": "wipro.com"})
    company_id = c_res.json()["id"]

    p_res = client.post(
        "/api/people",
        json={
            "company_id": company_id,
            "full_name": "Kiran Mehta",
            "job_title": "HR Manager",
            "email": "kiran.mehta@wipro.com",
            "email_status": "inferred",
        },
    )
    person_id = p_res.json()["id"]

    mock_mx = MagicMock()
    mock_mx.exchange = "mx1.wipro.com."

    with patch("dns.resolver.resolve", return_value=[mock_mx]):
        # 1. Explicit check with a different email
        explicit_res = client.post(
            "/api/email/verify",
            json={"person_id": person_id, "email": "other-address@gmail.com"},
        )
        assert explicit_res.status_code == 200
        assert explicit_res.json()["email"] == "other-address@gmail.com"
        assert explicit_res.json()["is_cached"] is False

        # 2. Normal check must ignore the explicit audit record and check the person's own email
        normal_res = client.post(
            "/api/email/verify",
            json={"person_id": person_id},
        )
        assert normal_res.status_code == 200
        normal_data = normal_res.json()
        assert normal_data["email"] == "kiran.mehta@wipro.com"
        assert normal_data["is_cached"] is False

    # 3. Repeated normal check hits the normal cached record for the person's own email
    cached_normal = client.post("/api/email/verify", json={"person_id": person_id})
    assert cached_normal.status_code == 200
    assert cached_normal.json()["is_cached"] is True
    assert cached_normal.json()["email"] == "kiran.mehta@wipro.com"


def test_sliding_window_rate_limiter_exceeded_and_anti_spoof():
    # Create limiter with low threshold: 3 requests per minute
    limiter = SlidingWindowRateLimiter(requests_per_minute=3, requests_per_day=10)

    class MockRequest:
        def __init__(self, spoofed_ip: str):
            self.client = type("Client", (), {"host": "198.51.100.10"})()
            self.headers = {"X-Forwarded-For": spoofed_ip}

    # Rotating X-Forwarded-For headers from untrusted client must NOT bypass rate limits
    limiter.check(MockRequest("10.0.0.1"))
    limiter.check(MockRequest("10.0.0.2"))
    limiter.check(MockRequest("10.0.0.3"))

    with pytest.raises(Exception) as excinfo:
        limiter.check(MockRequest("10.0.0.4"))
    assert "429" in str(excinfo.value)
    assert "Rate limit exceeded" in str(excinfo.value.detail)
