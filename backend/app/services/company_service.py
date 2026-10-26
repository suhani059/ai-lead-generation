from typing import List, Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from backend.app.models.company import Company
from backend.app.schemas.company import CompanyCreate, CompanyUpdate
from backend.app.repositories.company_repo import CompanyRepository
from backend.app.pipeline.normalization import normalize_domain, normalize_company_name


class CompanyService:
    def __init__(self, db: Session):
        self.repo = CompanyRepository(db)

    def get_company(self, company_id: int) -> Company:
        company = self.repo.get_by_id(company_id)
        if not company:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Company with id {company_id} not found",
            )
        return company

    def list_companies(self, skip: int = 0, limit: int = 50) -> List[Company]:
        return self.repo.list(skip=skip, limit=limit)

    def create_company(self, payload: CompanyCreate) -> Company:
        clean_domain = normalize_domain(payload.domain)
        if self.repo.get_by_domain(clean_domain):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Company with domain '{clean_domain}' already exists",
            )

        company = Company(
            name=payload.name.strip(),
            normalized_name=normalize_company_name(payload.name),
            domain=payload.domain.strip(),
            normalized_domain=clean_domain,
            website=payload.website.strip() if payload.website else f"https://{clean_domain}",
            industry=payload.industry.strip() if payload.industry else None,
            normalized_industry=payload.industry.strip().lower() if payload.industry else None,
            location=payload.location.strip() if payload.location else None,
            country=payload.country.strip() if payload.country else None,
        )
        try:
            return self.repo.create(company)
        except IntegrityError:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Integrity violation: company domain '{clean_domain}' already exists",
            )

    def update_company(self, company_id: int, payload: CompanyUpdate) -> Company:
        company = self.get_company(company_id)
        if payload.name is not None:
            company.name = payload.name.strip()
            company.normalized_name = payload.name.strip().lower()
        if payload.domain is not None:
            new_domain = payload.domain.strip().lower()
            existing = self.repo.get_by_domain(new_domain)
            if existing and existing.id != company.id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Company with domain '{new_domain}' already exists",
                )
            company.domain = payload.domain.strip()
            company.normalized_domain = new_domain
        if payload.website is not None:
            company.website = payload.website.strip()
        if payload.industry is not None:
            company.industry = payload.industry.strip()
            company.normalized_industry = payload.industry.strip().lower()
        if payload.location is not None:
            company.location = payload.location.strip()
        if payload.country is not None:
            company.country = payload.country.strip()

        return self.repo.update(company)

    def delete_company(self, company_id: int) -> None:
        company = self.get_company(company_id)
        self.repo.delete(company)
