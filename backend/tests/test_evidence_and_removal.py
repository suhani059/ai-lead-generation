from starlette.testclient import TestClient
from backend.app.core.config import settings
from backend.app.repositories.source_repo import SourceRepository


def test_add_and_retrieve_person_evidence(client: TestClient, db_session):
    # 1. Create company and person
    c_res = client.post("/api/companies", json={"name": "Zomato", "domain": "zomato.com"})
    company_id = c_res.json()["id"]

    p_res = client.post(
        "/api/people",
        json={
            "company_id": company_id,
            "full_name": "Deepinder Goyal",
            "job_title": "Founder & CEO",
            "profile_url": "https://example.com/deepinder",
            "email_status": "inferred",
        },
    )
    person_id = p_res.json()["id"]

    # 2. Add an evidentiary source and snippet
    source_repo = SourceRepository(db_session)
    source = source_repo.get_or_create(
        name="Official Leadership Page",
        source_type="company_website",
        base_url="https://zomato.com/leadership",
        reliability_score=0.95,
    )
    source_repo.add_person_evidence(
        person_id=person_id,
        source_id=source.id,
        source_url="https://zomato.com/leadership",
        extracted_snippet="Deepinder Goyal is the Founder and Chief Executive Officer of Zomato.",
        confidence_label="verified",
    )

    # 3. Retrieve lead detail and verify evidence
    detail_res = client.get(f"/api/people/{person_id}/detail")
    assert detail_res.status_code == 200
    data = detail_res.json()
    assert len(data["evidence"]) == 1
    evidence_item = data["evidence"][0]
    assert evidence_item["confidence_label"] == "verified"
    assert "Chief Executive Officer" in evidence_item["extracted_snippet"]
    assert evidence_item["source"]["name"] == "Official Leadership Page"
    assert evidence_item["source"]["reliability_score"] == 0.95


def test_removal_request_routes_public_to_admin_review_and_admin_approves(client: TestClient, monkeypatch):
    monkeypatch.setattr(settings, "ADMIN_API_KEY", "super-secret-admin-key")

    # 1. Create company and person
    c_res = client.post("/api/companies", json={"name": "Meridian", "domain": "meridian.example"})
    company_id = c_res.json()["id"]

    profile_url = "https://meridian.example/people/john-doe"
    p_res = client.post(
        "/api/people",
        json={
            "company_id": company_id,
            "full_name": "John Doe",
            "job_title": "Product Lead",
            "profile_url": profile_url,
            "email": "john.doe@meridian.example",
            "email_status": "inferred",
        },
    )
    person_id = p_res.json()["id"]

    # 2. Unauthenticated public removal submission routes to admin review without erasing records
    removal_res = client.post(
        "/api/removal-requests",
        json={
            "subject_name": "John Doe",
            "subject_profile_url": profile_url,
            "reason": "Please remove my personal professional profile in accordance with right-to-erasure.",
        },
    )
    assert removal_res.status_code == 201
    removal_data = removal_res.json()
    assert removal_data["status"] == "pending_admin_review"
    assert removal_data["processed_at"] is None
    assert "verification_token" not in removal_data

    # Person must still be active before admin review
    still_active = client.get(f"/api/people/{person_id}").json()
    assert still_active["is_active"] is True

    # 3. Unauthorized approval attempt is rejected with 403 Forbidden
    bad_confirm = client.post(
        f"/api/removal-requests/{removal_data['id']}/confirm",
        json={"token": "any-token"},
    )
    assert bad_confirm.status_code == 403

    # 4. Authorized admin review approval executes erasure
    admin_confirm = client.post(
        f"/api/removal-requests/{removal_data['id']}/confirm",
        json={},
        headers={"X-Admin-Key": "super-secret-admin-key"},
    )
    assert admin_confirm.status_code == 200
    assert admin_confirm.json()["status"] == "processed"
    assert admin_confirm.json()["processed_at"] is not None

    # 5. Verify person is now deactivated and contact identifiers cleared
    get_p = client.get(f"/api/people/{person_id}")
    assert get_p.status_code == 200
    updated_person = get_p.json()
    assert updated_person["is_active"] is False
    assert updated_person["profile_url"] is None
    assert updated_person["email"] is None


def test_removal_request_no_match_sets_manual_review_status(client: TestClient, monkeypatch):
    """If an approved removal request matches 0 records, status must be no_match_manual_review (not processed)."""
    monkeypatch.setattr(settings, "ADMIN_API_KEY", "super-secret-admin-key")

    res = client.post(
        "/api/removal-requests",
        json={
            "subject_name": "Nonexistent Person",
            "subject_email": "nobody@nonexistent.example",
            "reason": "Please remove my data if listed.",
        },
        headers={"X-Admin-Key": "super-secret-admin-key"},
    )
    assert res.status_code == 201
    data = res.json()
    assert data["status"] == "no_match_manual_review"
    assert data["processed_at"] is None


def test_admin_only_get_removal_review_queue(client: TestClient, monkeypatch):
    """Admin-only GET /api/removal-requests returns pending_admin_review and no_match_manual_review only."""
    monkeypatch.setattr(settings, "ADMIN_API_KEY", "super-secret-admin-key")

    # Create a matching person for one processed request
    c_res = client.post("/api/companies", json={"name": "Acme", "domain": "acme.example"})
    p_res = client.post(
        "/api/people",
        json={
            "company_id": c_res.json()["id"],
            "full_name": "Matched User",
            "job_title": "Engineer",
            "email": "matched@acme.example",
        },
    )
    assert p_res.status_code == 201

    # 1. Public request -> pending_admin_review
    r_pending = client.post(
        "/api/removal-requests",
        json={
            "subject_name": "Public Requester",
            "subject_email": "public@acme.example",
            "reason": "Remove my public listing please.",
        },
    )
    assert r_pending.json()["status"] == "pending_admin_review"

    # 2. Admin unmatched request -> no_match_manual_review
    r_nomatch = client.post(
        "/api/removal-requests",
        json={
            "subject_name": "Unmatched Requester",
            "subject_email": "missing@acme.example",
            "reason": "Remove my missing profile please.",
        },
        headers={"X-Admin-Key": "super-secret-admin-key"},
    )
    assert r_nomatch.json()["status"] == "no_match_manual_review"

    # 3. Admin matched request -> processed (should NOT appear in review queue)
    r_processed = client.post(
        "/api/removal-requests",
        json={
            "subject_name": "Matched User",
            "subject_email": "matched@acme.example",
            "reason": "Remove matched profile.",
        },
        headers={"X-Admin-Key": "super-secret-admin-key"},
    )
    assert r_processed.json()["status"] == "processed"

    # Unauthenticated or wrong admin key -> 403 Forbidden
    assert client.get("/api/removal-requests").status_code == 403
    assert client.get("/api/removal-requests", headers={"X-Admin-Key": "wrong"}).status_code == 403

    # Authorized admin -> returns only pending_admin_review and no_match_manual_review
    list_res = client.get("/api/removal-requests", headers={"X-Admin-Key": "super-secret-admin-key"})
    assert list_res.status_code == 200
    items = list_res.json()
    returned_ids = {item["id"] for item in items}
    returned_statuses = {item["status"] for item in items}

    assert r_pending.json()["id"] in returned_ids
    assert r_nomatch.json()["id"] in returned_ids
    assert r_processed.json()["id"] not in returned_ids
    assert returned_statuses == {"pending_admin_review", "no_match_manual_review"}
