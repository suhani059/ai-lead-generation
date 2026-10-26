from typing import List, Optional
from pydantic import BaseModel, Field


class ConfidenceBreakdown(BaseModel):
    overall_score: float = Field(..., ge=0.0, le=1.0, description="Overall confidence score (0.0 to 1.0)")
    source_reliability: float = Field(..., ge=0.0, le=1.0)
    title_match_score: float = Field(..., ge=0.0, le=1.0)
    independent_sources_count: int = Field(default=1)
    corroboration_score: float = Field(..., ge=0.0, le=1.0)
    recency_score: float = Field(..., ge=0.0, le=1.0)
    conflict_penalty: float = Field(default=0.0, ge=0.0, le=1.0)
    explanation: str = Field(..., description="Human-readable breakdown explaining the score")
