import pytest
from starlette.testclient import TestClient
from fastapi import Request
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

    # 2. Perform on-demand verification (First Check - Cache Miss)
    verify_res = client.post("/api/email/verify", json={"person_id": person_id})
    assert verify_res.status_code == 200
    v_data = verify_res.json()
    assert v_data["person_id"] == person_id
    assert v_data["email"] == "ananya.roy@wipro.com"
    assert v_data["email_status"] == "verified"
    assert v_data["mx_valid"] is True
    assert v_data["is_cached"] is False
    assert v_data["provider"] == "DNS-MX-Engine"

    # Verify person record was updated in database
    get_p = client.get(f"/api/people/{person_id}")
    assert get_p.json()["email_status"] == "verified"
    assert get_p.json()["email"] == "ananya.roy@wipro.com"

    # 3. Perform on-demand verification again (Second Check - 30-Day Cache Hit)
    cache_verify_res = client.post("/api/email/verify", json={"person_id": person_id})
    assert cache_verify_res.status_code == 200
    cache_data = cache_verify_res.json()
    assert cache_data["is_cached"] is True
    assert cache_data["email_status"] == "verified"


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

    verify_res = client.post("/api/email/verify", json={"person_id": person_id})
    assert verify_res.status_code == 200
    data = verify_res.json()
    assert data["mx_valid"] is False
    assert data["email_status"] == "invalid"


def test_sliding_window_rate_limiter_exceeded():
    # Create limiter with low threshold: 3 requests per minute
    limiter = SlidingWindowRateLimiter(requests_per_minute=3, requests_per_day=10)

    # Mock minimal request
    class MockRequest:
        client = type("Client", (), {"host": "127.0.0.1"})()
        headers = {}

    req = MockRequest()

    # First 3 calls succeed
    limiter.check(req)
    limiter.check(req)
    limiter.check(req)

    # 4th call must raise HTTPException 429
    with pytest.raises(Exception) as excinfo:
        limiter.check(req)
    assert "429" in str(excinfo.value)
    assert "Rate limit exceeded" in str(excinfo.value.detail)
