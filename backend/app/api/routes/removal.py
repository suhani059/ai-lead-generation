from typing import Optional
from fastapi import APIRouter, Depends, Header, Request, status
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.rate_limiter import standard_limiter
from backend.app.schemas.removal import (
    RemovalRequestCreate,
    RemovalConfirmRequest,
    RemovalRequestRead,
)
from backend.app.services.removal_service import RemovalService

router = APIRouter(prefix="/removal-requests", tags=["Compliance & Privacy"])


@router.post("", response_model=RemovalRequestRead, status_code=status.HTTP_201_CREATED)
def submit_removal_request(
    request: Request,
    payload: RemovalRequestCreate,
    x_admin_key: Optional[str] = Header(default=None, alias="X-Admin-Key"),
    db: Session = Depends(get_db),
):
    """
    Submit a data subject removal request (GDPR/CCPA compliance).
    Public requests require identity verification via /confirm before erasure occurs.
    Authorized compliance admins with X-Admin-Key may execute immediately.
    """
    standard_limiter.check(request)
    return RemovalService(db).process_removal_request(payload, admin_key=x_admin_key)


@router.post("/{request_id}/confirm", response_model=RemovalRequestRead)
def confirm_removal_request(
    request: Request,
    request_id: int,
    payload: RemovalConfirmRequest,
    x_admin_key: Optional[str] = Header(default=None, alias="X-Admin-Key"),
    db: Session = Depends(get_db),
):
    """
    Confirm and execute a pending removal request using its verification token or X-Admin-Key.
    """
    standard_limiter.check(request)
    return RemovalService(db).confirm_removal_request(
        request_id=request_id,
        token=payload.token,
        admin_key=x_admin_key,
    )
