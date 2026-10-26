from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy import select

from backend.app.models.removal_request import RemovalRequest
from backend.app.models.person import Person
from backend.app.schemas.removal import RemovalRequestCreate, RemovalRequestRead
from backend.app.repositories.removal_repo import RemovalRepository


class RemovalService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = RemovalRepository(db)

    def process_removal_request(self, payload: RemovalRequestCreate) -> RemovalRequest:
        # 1. Locate and purge/deactivate matching individuals to comply with privacy laws
        stmt = select(Person)
        matched_people = []

        if payload.subject_profile_url:
            stmt_url = select(Person).where(Person.profile_url == payload.subject_profile_url.strip())
            matched_people.extend(self.db.scalars(stmt_url).all())

        if payload.subject_email:
            stmt_email = select(Person).where(Person.email == payload.subject_email.strip().lower())
            matched_people.extend(self.db.scalars(stmt_email).all())

        # Deduplicate matched people
        unique_people = {p.id: p for p in matched_people}.values()

        # Mark matching persons as inactive and clear reachable personal identifiers
        for person in unique_people:
            person.is_active = False
            person.email = None
            person.profile_url = None

        req = RemovalRequest(
            subject_name=payload.subject_name.strip(),
            subject_email=payload.subject_email.strip().lower() if payload.subject_email else None,
            subject_profile_url=payload.subject_profile_url.strip() if payload.subject_profile_url else None,
            reason=payload.reason.strip(),
            status="processed",
            processed_at=datetime.now(timezone.utc),
        )

        self.db.add(req)
        self.db.commit()
        self.db.refresh(req)
        return req
