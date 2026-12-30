from starlette.testclient import TestClient
from backend.app.services.search_service import SearchService
from backend.app.sources.base import DiscoveredLead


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


def test_non_demo_lead_field_labels_depend_on_evidence_not_demo_flag(db_session):
    """Non-demo leads from low/unverified sources must be labelled 'inferred', not 'verified'."""
    class StubUnverifiedRouter:
        def discover(self, parsed_query):
            return [
                DiscoveredLead(
                    full_name="Alex Rivera",
                    job_title="Engineering Lead",
                    company_name="CloudScale Labs",
                    company_domain="cloudscale.org",
                    company_website="https://cloudscale.org",
                    location="Austin",
                    country="United States",
                    email=None,
                    email_status="unavailable",
                    source_name="Third-Party Aggregator",
                    source_url="https://aggregator.org/list",
                    extracted_snippet="Listed under tech teams.",
                    source_reliability=0.70,
                    is_demo=False,
                )
            ], "Stub Aggregator"

    svc = SearchService(db_session, router=StubUnverifiedRouter())
    job = svc.create_or_get_cached_search("Find Engineering Lead at cloudscale.org")
    svc.execute_pipeline(job.id)
    detail = svc.get_search_detail(job.id)

    assert len(detail.leads) == 1
    lead = detail.leads[0]
    # Even though is_demo=False, reliability < 0.9 & snippet doesn't verify claims -> inferred!
    assert lead.field_labels["full_name"] == "inferred"
    assert lead.field_labels["job_title"] == "inferred"
    assert lead.field_labels["company_name"] == "inferred"
    assert lead.field_labels["company_domain"] == "inferred"


def test_non_demo_lead_with_verified_evidence_marks_corroborated_fields_verified(db_session):
    """Non-demo leads with high-reliability verified snippets mark corroborated claims 'verified'."""
    class StubVerifiedRouter:
        def discover(self, parsed_query):
            return [
                DiscoveredLead(
                    full_name="Elena Rostova",
                    job_title="VP of Engineering",
                    company_name="CloudScale Labs",
                    company_domain="cloudscale.org",
                    company_website="https://cloudscale.org",
                    location="Austin",
                    country="United States",
                    email="elena@cloudscale.org",
                    email_status="verified",
                    source_name="CloudScale Official Leadership",
                    source_url="https://cloudscale.org/leadership",
                    extracted_snippet="Elena Rostova serves as VP of Engineering at CloudScale Labs (cloudscale.org).",
                    source_reliability=0.95,
                    is_demo=False,
                )
            ], "Official Site"

    svc = SearchService(db_session, router=StubVerifiedRouter())
    job = svc.create_or_get_cached_search("Find VP of Engineering at cloudscale.org")
    svc.execute_pipeline(job.id)
    detail = svc.get_search_detail(job.id)

    assert len(detail.leads) == 1
    lead = detail.leads[0]
    assert lead.field_labels["full_name"] == "verified"
    assert lead.field_labels["job_title"] == "verified"
    assert lead.field_labels["company_name"] == "verified"
    assert lead.field_labels["company_domain"] == "verified"
