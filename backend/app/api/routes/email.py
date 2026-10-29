from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.rate_limiter import email_limiter
from backend.app.schemas.email import EmailVerificationRequest, EmailVerificationResponse
from backend.app.services.email_verification_service import EmailVerificationService

router = APIRouter(prefix="/email", tags=["Email Verification"])


@router.post("/verify", response_model=EmailVerificationResponse)
def verify_email(
    request: Request,
    payload: EmailVerificationRequest,
    db: Session = Depends(get_db),
):
    """
    On-Demand Professional Email Verification.
    Performs domain MX check and provider validation strictly upon user request.
    Caches deliverability checks for 30 days.
    """
    # Enforce email rate limiter and per-user quotas
    email_limiter.check(request)

    service = EmailVerificationService(db)
    return service.verify_person_email(
        person_id=payload.person_id,
        explicit_email=payload.email,
    )
