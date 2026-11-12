from typing import Optional
from pydantic import BaseModel, Field, field_validator


class ParsedQuery(BaseModel):
    role: str = Field(..., description="Target job title or role, e.g. HR Manager, Software Engineer")
    role_family: Optional[str] = Field(None, description="Derived role family, e.g. Human Resources, Engineering")
    seniority: Optional[str] = Field(None, description="Seniority level, e.g. Manager, Director, C-Level, Senior, Entry")
    company: Optional[str] = Field(None, description="Target company name or domain, e.g. Stripe, Infosys")
    industry: Optional[str] = Field(None, description="Target industry, e.g. Technology, Finance, Healthcare")
    location: Optional[str] = Field(None, description="Target city or region, e.g. Bengaluru, Mumbai, London")
    country: str = Field(default="Global", description="Target country name or 'Global' (e.g. India, United States, Global)")
    limit: int = Field(default=10, ge=1, le=50, description="Number of leads to retrieve (1 to 50)")
    raw_query: str = Field(..., description="Original user prompt")

    @field_validator("country", mode="before")
    @classmethod
    def normalize_country(cls, v):
        if not v or str(v).strip().lower() in ["global", "any", "worldwide", "all"]:
            return "Global"
        clean = str(v).strip().title()
        if clean.lower() in ["in", "india", "bharat"]:
            return "India"
        if clean.lower() in ["us", "usa", "united states", "united states of america"]:
            return "United States"
        return clean
