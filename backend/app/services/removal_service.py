import secrets
from datetime import datetime, timezone
from typing import Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select

from backend.app.core.config import settings
from backend.app.models.removal_request import RemovalRequest
from backend.app.models.person import Person
from backend.app.schemas.removal import RemovalRequestCreate
from backend.app.repositories.removal_repo import RemovalRepository


class RemovalService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = RemovalRepository(db)

    @staticmethod
    def _is_valid_admin(admin_key: Optional[str]) -> bool:
        if not settings.ADMIN_API_KEY or not admin_key:
            return False
        return secrets.compare_digest(admin_key.strip(), settings.ADMIN_API_KEY.strip())

    def _execute_erasure(self, req: RemovalRequest) -> None:
        """Deactivate matching individuals and redact contact identifiers."""
        matched_people = []

        if req.subject_profile_url:
            stmt_url = select(Person).where(Person.profile_url == req.subject_profile_url.strip())
            matched_people.extend(self.db.scalars(stmt_url).all())

        if req.subject_email:
            stmt_email = select(Person).where(Person.email == req.subject_email.strip().lower())
            matched_people.extend(self.db.scalars(stmt_email).all())

        unique_people = {p.id: p for p in matched_people}.values()
        for person in unique_people:
            person.is_active = False
            person.email = None
            person.profile_url = None

        req.status = "processed"
        req.verification_token = None
        req.processed_at = datetime.now(timezone.utc)

    def process_removal_request(
        self,
        payload: RemovalRequestCreate,
        admin_key: Optional[str] = None,
    ) -> RemovalRequest:
        """
        Log a removal request.
        - Authorized admin (valid X-Admin-Key): executes erasure immediately.
        - Public unauthenticated caller: creates pending_verification record with token;
          never erases records until verified via /confirm.
        """
        req = RemovalRequest(
            subject_name=payload.subject_name.strip(),
            subject_email=payload.subject_email.strip().lower() if payload.subject_email else None,
            subject_profile_url=payload.subject_profile_url.strip() if payload.subject_profile_url else None,
            reason=payload.reason.strip(),
            status="pending_verification",
            verification_token=secrets.token_urlsafe(24),
        )

        if self._is_valid_admin(admin_key):
            self._execute_erasure(req)

        self.db.add(req)
        self.db.commit()
        self.db.refresh(req)
        return req

    def confirm_removal_request(
        self,
        request_id: int,
        token: Optional[str] = None,
        admin_key: Optional[str] = None,
    ) -> RemovalRequest:
        """Confirm and execute erasure only if the caller proves token ownership or admin authority."""
        req = self.db.get(RemovalRequest, request_id)
        if not req:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Removal request {request_id} not found",
            )

        if req.status == "processed":
            return req

        authorized = self._is_valid_admin(admin_key) or (
            bool(req.verification_token)
            and bool(token)
            and secrets.compare_digest(req.verification_token, token.strip())
        )
        if not authorized:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Identity verification failed: valid confirmation token or admin key required.",
            )

        self._execute_erasure(req)
        self.db.commit()
        self.db.refresh(req)
        return req
