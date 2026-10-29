from fastapi import APIRouter, Depends, BackgroundTasks, HTTPException, Request, status
from sqlalchemy.orm import Session

from backend.app.core.database import get_db, SessionLocal
from backend.app.core.rate_limiter import standard_limiter
from backend.app.schemas.search import (
    SearchRequest,
    SearchJobStatus,
    SearchDetailResponse,
)
from backend.app.services.search_service import SearchService

router = APIRouter(prefix="/search", tags=["Search Pipeline"])


def _run_search_background(search_id: int):
    """Isolated background task runner with its own database session."""
    from backend.app.main import app
    override = app.dependency_overrides.get(get_db)
    if override:
        db_gen = override()
        db = next(db_gen)
        try:
            SearchService(db).execute_pipeline(search_id)
        finally:
            try:
                next(db_gen)
            except StopIteration:
                pass
        return

    db = SessionLocal()
    try:
        service = SearchService(db)
        service.execute_pipeline(search_id)
    finally:
        db.close()


@router.post("", response_model=SearchJobStatus, status_code=status.HTTP_202_ACCEPTED)
def create_search(
    request: Request,
    payload: SearchRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """
    Submits a natural language query for background lead discovery.
    Returns immediately with search_id for polling.
    Utilizes 24-hour shared query cache for identical normalized queries.
    """
    standard_limiter.check(request)
    service = SearchService(db)
    job = service.create_or_get_cached_search(payload.query)

    # If cache miss and job is pending, trigger asynchronous background pipeline
    if not job.is_cached and job.status == "pending":
        background_tasks.add_task(_run_search_background, job.id)

    return job


@router.get("/{search_id}", response_model=SearchDetailResponse)
def get_search_status(
    search_id: int,
    db: Session = Depends(get_db),
):
    """
    Poll search execution status and retrieve discovered leads with evidence and score breakdown.
    """
    service = SearchService(db)
    detail = service.get_search_detail(search_id)
    if not detail:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Search job {search_id} not found",
        )
    return detail
