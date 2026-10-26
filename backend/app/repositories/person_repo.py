from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import select
from backend.app.models.person import Person


class PersonRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, person_id: int) -> Optional[Person]:
        return self.db.get(Person, person_id)

    def get_by_profile_url(self, profile_url: str) -> Optional[Person]:
        if not profile_url:
            return None
        stmt = select(Person).where(Person.profile_url == profile_url.strip())
        return self.db.scalars(stmt).first()

    def get_by_composite_identity(
        self,
        normalized_name: str,
        company_id: int,
        normalized_title: str,
    ) -> Optional[Person]:
        stmt = select(Person).where(
            Person.normalized_name == normalized_name,
            Person.company_id == company_id,
            Person.normalized_title == normalized_title,
        )
        return self.db.scalars(stmt).first()

    def list(self, skip: int = 0, limit: int = 50, company_id: Optional[int] = None) -> List[Person]:
        stmt = select(Person)
        if company_id is not None:
            stmt = stmt.where(Person.company_id == company_id)
        stmt = stmt.offset(skip).limit(limit)
        return list(self.db.scalars(stmt).all())

    def create(self, person: Person) -> Person:
        self.db.add(person)
        self.db.commit()
        self.db.refresh(person)
        return person

    def update(self, person: Person) -> Person:
        self.db.commit()
        self.db.refresh(person)
        return person

    def delete(self, person: Person) -> None:
        self.db.delete(person)
        self.db.commit()
