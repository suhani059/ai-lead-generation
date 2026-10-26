from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict, Field
from backend.app.schemas.company import CompanyRead
from backend.app.schemas.evidence import PersonSourceRead


class PersonBase(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=255)
    job_title: str = Field(..., min_length=1, max_length=255)
    location: Optional[str] = None
    country: Optional[str] = None
    profile_url: Optional[str] = None
    email: Optional[str] = None
    email_status: str = Field(default="unavailable", pattern="^(verified|inferred|unavailable)$")


class PersonCreate(PersonBase):
    company_id: int
    role_family: Optional[str] = None
    seniority_level: Optional[str] = None
    email_inferred_pattern: Optional[str] = None


class PersonUpdate(BaseModel):
    full_name: Optional[str] = None
    job_title: Optional[str] = None
    role_family: Optional[str] = None
    seniority_level: Optional[str] = None
    location: Optional[str] = None
    country: Optional[str] = None
    profile_url: Optional[str] = None
    email: Optional[str] = None
    email_status: Optional[str] = None
    is_active: Optional[bool] = None


class PersonRead(PersonBase):
    id: int
    company_id: int
    normalized_name: str
    normalized_title: str
    role_family: Optional[str] = None
    seniority_level: Optional[str] = None
    email_inferred_pattern: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime
    company: Optional[CompanyRead] = None

    model_config = ConfigDict(from_attributes=True)


class PersonDetailRead(PersonRead):
    evidence: List[PersonSourceRead] = []
