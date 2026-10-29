from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, ConfigDict, Field


class EmailVerificationRequest(BaseModel):
    person_id: int = Field(..., description="ID of the person whose professional email to verify")
    email: Optional[str] = Field(None, description="Optional explicit email address to test")


class EmailVerificationResponse(BaseModel):
    person_id: int
    email: str
    email_status: str  # verified | invalid | inferred | risky
    mx_valid: bool
    provider: str
    is_cached: bool
    verified_at: datetime
    details: Optional[Dict[str, Any]] = None

    model_config = ConfigDict(from_attributes=True)
