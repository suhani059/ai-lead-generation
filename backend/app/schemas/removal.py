from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class RemovalRequestCreate(BaseModel):
    subject_name: str = Field(..., min_length=1, max_length=255)
    subject_email: Optional[str] = None
    subject_profile_url: Optional[str] = None
    reason: str = Field(..., min_length=5, max_length=1000)


class RemovalConfirmRequest(BaseModel):
    token: Optional[str] = Field(None, description="Verification token issued for this removal request")


class RemovalRequestRead(BaseModel):
    id: int
    subject_name: str
    subject_email: Optional[str] = None
    subject_profile_url: Optional[str] = None
    reason: str
    status: str
    processed_at: Optional[datetime] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
