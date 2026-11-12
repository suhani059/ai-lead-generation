from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.services.search_service import SearchService

router = APIRouter(prefix="/providers", tags=["Providers & Quotas"])


@router.get("/status")
def get_providers_status(db: Session = Depends(get_db)):
    """
    Inspect real-time remaining credits, quota limits, and circuit-breaker status
    across Hunter.io, Apollo.io, and fallback discovery providers.
    """
    service = SearchService(db)
    quotas = service.router.get_provider_quotas()
    return {
        provider_key: quota.model_dump()
        for provider_key, quota in quotas.items()
    }
