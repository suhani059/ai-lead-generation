from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class SourceBase(BaseModel):
    name: str = Field(..., max_length=255)
    source_type: str = Field(..., max_length=50)
    base_url: Optional[str] = None
    reliability_score: float = Field(default=0.8, ge=0.0, le=1.0)


class SourceCreate(SourceBase):
    pass


class SourceRead(SourceBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PersonSourceRead(BaseModel):
    id: int
    person_id: int
    source_id: int
    source_url: str
    extracted_snippet: str
    confidence_label: str  # verified | inferred | unavailable
    created_at: datetime
    source: Optional[SourceRead] = None

    model_config = ConfigDict(from_attributes=True)


class CompanySourceRead(BaseModel):
    id: int
    company_id: int
    source_id: int
    source_url: str
    extracted_snippet: str
    created_at: datetime
    source: Optional[SourceRead] = None

    model_config = ConfigDict(from_attributes=True)
