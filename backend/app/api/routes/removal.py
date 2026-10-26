from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.schemas.removal import RemovalRequestCreate, RemovalRequestRead
from backend.app.services.removal_service import RemovalService

router = APIRouter(prefix="/removal-requests", tags=["Compliance & Privacy"])


@router.post("", response_model=RemovalRequestRead, status_code=status.HTTP_201_CREATED)
def submit_removal_request(
    payload: RemovalRequestCreate,
    db: Session = Depends(get_db),
):
    """
    Submit a data subject removal request (GDPR/CCPA compliance).
    Automatically expunges or deactivates personal contact details.
    """
    return RemovalService(db).process_removal_request(payload)
