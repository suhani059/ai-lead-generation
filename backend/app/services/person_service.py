from typing import List, Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from backend.app.models.person import Person
from backend.app.schemas.person import PersonCreate, PersonUpdate
from backend.app.repositories.person_repo import PersonRepository
from backend.app.repositories.company_repo import CompanyRepository
from backend.app.pipeline.normalization import normalize_person_name, classify_title


class PersonService:
    def __init__(self, db: Session):
        self.repo = PersonRepository(db)
        self.company_repo = CompanyRepository(db)

    def get_person(self, person_id: int) -> Person:
        person = self.repo.get_by_id(person_id)
        if not person:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Person with id {person_id} not found",
            )
        return person

    def list_people(
        self,
        skip: int = 0,
        limit: int = 50,
        company_id: Optional[int] = None,
    ) -> List[Person]:
        return self.repo.list(skip=skip, limit=limit, company_id=company_id)

    def create_person(self, payload: PersonCreate) -> Person:
        # 1. Verify company exists
        company = self.company_repo.get_by_id(payload.company_id)
        if not company:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Cannot associate person: Company {payload.company_id} does not exist",
            )

        display_name, norm_name = normalize_person_name(payload.full_name)
        norm_title, detected_family, detected_seniority = classify_title(payload.job_title)

        # 2. Check profile_url uniqueness if provided
        if payload.profile_url:
            clean_url = payload.profile_url.strip()
            if self.repo.get_by_profile_url(clean_url):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Person with profile URL '{clean_url}' already exists",
                )
        else:
            clean_url = None

        # 3. Check composite unique identity
        existing_composite = self.repo.get_by_composite_identity(
            normalized_name=norm_name,
            company_id=payload.company_id,
            normalized_title=norm_title,
        )
        if existing_composite:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Person '{payload.full_name}' with title '{payload.job_title}' already exists at this company",
            )

        person = Person(
            company_id=payload.company_id,
            full_name=display_name or payload.full_name.strip(),
            normalized_name=norm_name,
            job_title=payload.job_title.strip(),
            normalized_title=norm_title,
            role_family=payload.role_family or detected_family,
            seniority_level=payload.seniority_level or detected_seniority,
            location=payload.location.strip() if payload.location else None,
            country=payload.country.strip() if payload.country else None,
            profile_url=clean_url,
            email=payload.email.strip().lower() if payload.email else None,
            email_status=payload.email_status or "unavailable",
            email_inferred_pattern=payload.email_inferred_pattern,
            is_active=True,
        )
        try:
            return self.repo.create(person)
        except IntegrityError:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Integrity violation: duplicate person record",
            )

    def update_person(self, person_id: int, payload: PersonUpdate) -> Person:
        person = self.get_person(person_id)

        if payload.full_name is not None:
            person.full_name = payload.full_name.strip()
            person.normalized_name = payload.full_name.strip().lower()
        if payload.job_title is not None:
            person.job_title = payload.job_title.strip()
            person.normalized_title = payload.job_title.strip().lower()
        if payload.role_family is not None:
            person.role_family = payload.role_family.strip()
        if payload.seniority_level is not None:
            person.seniority_level = payload.seniority_level.strip()
        if payload.location is not None:
            person.location = payload.location.strip()
        if payload.country is not None:
            person.country = payload.country.strip()
        if payload.profile_url is not None:
            clean_url = payload.profile_url.strip()
            existing = self.repo.get_by_profile_url(clean_url)
            if existing and existing.id != person.id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Person with profile URL '{clean_url}' already exists",
                )
            person.profile_url = clean_url
        if payload.email is not None:
            person.email = payload.email.strip().lower()
        if payload.email_status is not None:
            person.email_status = payload.email_status
        if payload.is_active is not None:
            person.is_active = payload.is_active

        return self.repo.update(person)

    def delete_person(self, person_id: int) -> None:
        person = self.get_person(person_id)
        self.repo.delete(person)
