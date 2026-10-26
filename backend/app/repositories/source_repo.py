from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import select
from backend.app.models.source import Source, PersonSource, CompanySource


class SourceRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_or_create(
        self,
        name: str,
        source_type: str,
        base_url: Optional[str] = None,
        reliability_score: float = 0.8,
    ) -> Source:
        stmt = select(Source).where(Source.name == name)
        existing = self.db.scalars(stmt).first()
        if existing:
            return existing

        source = Source(
            name=name,
            source_type=source_type,
            base_url=base_url,
            reliability_score=reliability_score,
        )
        self.db.add(source)
        self.db.commit()
        self.db.refresh(source)
        return source

    def add_person_evidence(
        self,
        person_id: int,
        source_id: int,
        source_url: str,
        extracted_snippet: str,
        confidence_label: str = "inferred",
    ) -> PersonSource:
        ps = PersonSource(
            person_id=person_id,
            source_id=source_id,
            source_url=source_url,
            extracted_snippet=extracted_snippet,
            confidence_label=confidence_label,
        )
        self.db.add(ps)
        self.db.commit()
        self.db.refresh(ps)
        return ps

    def add_company_evidence(
        self,
        company_id: int,
        source_id: int,
        source_url: str,
        extracted_snippet: str,
    ) -> CompanySource:
        cs = CompanySource(
            company_id=company_id,
            source_id=source_id,
            source_url=source_url,
            extracted_snippet=extracted_snippet,
        )
        self.db.add(cs)
        self.db.commit()
        self.db.refresh(cs)
        return cs

    def get_person_evidence(self, person_id: int) -> List[PersonSource]:
        stmt = select(PersonSource).where(PersonSource.person_id == person_id)
        return list(self.db.scalars(stmt).all())
