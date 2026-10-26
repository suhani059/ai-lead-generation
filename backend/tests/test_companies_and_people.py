from starlette.testclient import TestClient


def test_create_and_get_company(client: TestClient):
    response = client.post(
        "/api/companies",
        json={
            "name": "Infosys Limited",
            "domain": "infosys.com",
            "website": "https://www.infosys.com",
            "industry": "Information Technology",
            "location": "Bengaluru",
            "country": "India",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["id"] is not None
    assert data["normalized_domain"] == "infosys.com"
    assert data["normalized_name"] == "infosys limited"

    # Fetch by ID
    get_res = client.get(f"/api/companies/{data['id']}")
    assert get_res.status_code == 200
    assert get_res.json()["name"] == "Infosys Limited"


def test_duplicate_company_domain_conflict(client: TestClient):
    client.post(
        "/api/companies",
        json={"name": "Tata Consultancy Services", "domain": "tcs.com"},
    )
    # Attempt duplicate insert
    dup_res = client.post(
        "/api/companies",
        json={"name": "TCS Global", "domain": "TCS.COM"},
    )
    assert dup_res.status_code == 409
    assert "already exists" in dup_res.json()["detail"]


def test_get_nonexistent_company_returns_404(client: TestClient):
    response = client.get("/api/companies/99999")
    assert response.status_code == 404


def test_create_person_success_and_duplicate_prevention(client: TestClient):
    # 1. Create parent company
    company_res = client.post(
        "/api/companies",
        json={"name": "Wipro", "domain": "wipro.com"},
    )
    company_id = company_res.json()["id"]

    # 2. Create person
    person_res = client.post(
        "/api/people",
        json={
            "company_id": company_id,
            "full_name": "Rohan Verma",
            "job_title": "HR Manager",
            "location": "Hyderabad",
            "country": "India",
            "profile_url": "https://example.com/rohan-verma",
            "email_status": "unavailable",
        },
    )
    assert person_res.status_code == 201
    person_data = person_res.json()
    assert person_data["normalized_name"] == "rohan verma"
    assert person_data["normalized_title"] == "hr manager"

    # 3. Attempt duplicate composite key (same name, same company, same title)
    dup_composite_res = client.post(
        "/api/people",
        json={
            "company_id": company_id,
            "full_name": "Rohan Verma",
            "job_title": "HR Manager",
            "profile_url": "https://example.com/rohan-verma-2",
        },
    )
    assert dup_composite_res.status_code == 409
    assert "already exists at this company" in dup_composite_res.json()["detail"]

    # 4. Attempt duplicate profile URL
    dup_url_res = client.post(
        "/api/people",
        json={
            "company_id": company_id,
            "full_name": "Different Name",
            "job_title": "Recruiter",
            "profile_url": "https://example.com/rohan-verma",
        },
    )
    assert dup_url_res.status_code == 409
    assert "already exists" in dup_url_res.json()["detail"]


def test_create_person_invalid_company_returns_404(client: TestClient):
    response = client.post(
        "/api/people",
        json={
            "company_id": 99999,
            "full_name": "Ghost Employee",
            "job_title": "Engineer",
        },
    )
    assert response.status_code == 404
    assert "Company 99999 does not exist" in response.json()["detail"]


def test_cascade_delete_company_removes_people(client: TestClient):
    # Create company and person
    c_res = client.post("/api/companies", json={"name": "HCL", "domain": "hcl.com"})
    c_id = c_res.json()["id"]

    p_res = client.post(
        "/api/people",
        json={"company_id": c_id, "full_name": "Ananya Roy", "job_title": "Talent Lead"},
    )
    p_id = p_res.json()["id"]

    # Delete company
    del_res = client.delete(f"/api/companies/{c_id}")
    assert del_res.status_code == 204

    # Person should now be gone (404)
    get_p = client.get(f"/api/people/{p_id}")
    assert get_p.status_code == 404
