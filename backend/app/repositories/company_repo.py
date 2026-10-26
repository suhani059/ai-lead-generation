from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import select
from backend.app.models.company import Company


class CompanyRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, company_id: int) -> Optional[Company]:
        return self.db.get(Company, company_id)

    def get_by_domain(self, domain: str) -> Optional[Company]:
        stmt = select(Company).where(Company.normalized_domain == domain.strip().lower())
        return self.db.scalars(stmt).first()

    def list(self, skip: int = 0, limit: int = 50) -> List[Company]:
        stmt = select(Company).offset(skip).limit(limit)
        return list(self.db.scalars(stmt).all())

    def create(self, company: Company) -> Company:
        self.db.add(company)
        self.db.commit()
        self.db.refresh(company)
        return company

    def update(self, company: Company) -> Company:
        self.db.commit()
        self.db.refresh(company)
        return company

    def delete(self, company: Company) -> None:
        self.db.delete(company)
        self.db.commit()
