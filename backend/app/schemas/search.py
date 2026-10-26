from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, ConfigDict, Field
from backend.app.schemas.scoring import ConfidenceBreakdown


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=500, description="Natural language search query")


class SearchJobStatus(BaseModel):
    id: int
    query_text: str
    status: str  # pending | processing | completed | failed
    country: str
    leads_count: int
    is_cached: bool
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SourceEvidenceItem(BaseModel):
    source_name: str
    source_url: str
    snippet: str
    confidence_label: str  # verified | inferred | unavailable
    observed_at: datetime


class LeadSearchResult(BaseModel):
    id: int
    full_name: str
    job_title: str
    company_name: str
    company_domain: str
    company_website: Optional[str] = None
    industry: Optional[str] = None
    location: Optional[str] = None
    country: Optional[str] = None
    public_profile_url: Optional[str] = None
    email: Optional[str] = None
    email_status: str  # verified | inferred | unavailable
    confidence_score: float
    confidence_breakdown: Optional[ConfidenceBreakdown] = None
    sources: List[SourceEvidenceItem] = []
    last_observed: datetime
    field_labels: Dict[str, str] = Field(
        default_factory=lambda: {
            "full_name": "verified",
            "job_title": "verified",
            "company_name": "verified",
            "company_domain": "verified",
            "email": "unavailable",
            "location": "inferred",
        }
    )


class SearchDetailResponse(BaseModel):
    job: SearchJobStatus
    leads: List[LeadSearchResult] = []
