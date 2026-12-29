from starlette.testclient import TestClient
from backend.app.services.search_service import SearchService


def test_search_pipeline_execution_and_caching(client: TestClient, db_session):
    # 1. Submit initial search request (Cache Miss)
    query = "Find HR Managers at technology companies in India"
    search_res = client.post("/api/search", json={"query": query})
    assert search_res.status_code == 202
    job_data = search_res.json()
    assert job_data["id"] is not None
    assert job_data["is_cached"] is False
    search_id = job_data["id"]

    # In test context with TestClient, execute pipeline directly via service
    search_service = SearchService(db_session)
    completed_job = search_service.execute_pipeline(search_id)
    assert completed_job.status == "completed"
    assert completed_job.leads_count >= 1

    # 2. Poll search status endpoint
    poll_res = client.get(f"/api/search/{search_id}")
    assert poll_res.status_code == 200
    detail = poll_res.json()
    assert detail["job"]["status"] == "completed"
    assert len(detail["leads"]) >= 1

    first_lead = detail["leads"][0]
    assert first_lead["company_domain"] != ""
    assert first_lead["confidence_score"] > 0.3
    assert len(first_lead["sources"]) >= 1
    assert "snippet" in first_lead["sources"][0]
    # Offline demo fallback records must NEVER be marked "verified"
    assert first_lead["field_labels"]["full_name"] == "inferred"

    # 3. Submit identical query with different casing/spacing (Cache Hit)
    duplicate_query = "   FIND   hr   managers at technology companies in INDIA   "
    cache_res = client.post("/api/search", json={"query": duplicate_query})
    assert cache_res.status_code == 202
    cache_data = cache_res.json()
    # Must immediately return cached completed run
    assert cache_data["is_cached"] is True
    assert cache_data["status"] == "completed"
    assert cache_data["leads_count"] == completed_job.leads_count


def test_list_and_filter_leads(client: TestClient, db_session):
    # Execute a search to populate database
    search_service = SearchService(db_session)
    job = search_service.create_or_get_cached_search("Find Software Engineers in India")
    search_service.execute_pipeline(job.id)

    # 1. List all leads
    leads_res = client.get("/api/leads")
    assert leads_res.status_code == 200
    all_leads = leads_res.json()
    assert len(all_leads) >= 1

    first_lead_id = all_leads[0]["id"]

    # 2. Filter by country
    india_res = client.get("/api/leads?country=India")
    assert india_res.status_code == 200
    for lead in india_res.json():
        assert "india" in lead["country"].lower()

    # 3. Get single lead detail
    detail_res = client.get(f"/api/leads/{first_lead_id}")
    assert detail_res.status_code == 200
    single_lead = detail_res.json()
    assert single_lead["id"] == first_lead_id
    assert single_lead["confidence_breakdown"] is not None
    assert single_lead["confidence_breakdown"]["source_reliability"] > 0.0
