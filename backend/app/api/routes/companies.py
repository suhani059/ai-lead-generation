from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.schemas.company import CompanyCreate, CompanyUpdate, CompanyRead
from backend.app.services.company_service import CompanyService

router = APIRouter(prefix="/companies", tags=["Companies"])


@router.get("", response_model=List[CompanyRead])
def list_companies(
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    """List all companies with pagination."""
    return CompanyService(db).list_companies(skip=skip, limit=limit)


@router.post("", response_model=CompanyRead, status_code=status.HTTP_201_CREATED)
def create_company(
    payload: CompanyCreate,
    db: Session = Depends(get_db),
):
    """Create a new company with unique domain validation."""
    return CompanyService(db).create_company(payload)


@router.get("/{company_id}", response_model=CompanyRead)
def get_company(
    company_id: int,
    db: Session = Depends(get_db),
):
    """Retrieve a company by its unique ID."""
    return CompanyService(db).get_company(company_id)


@router.put("/{company_id}", response_model=CompanyRead)
def update_company(
    company_id: int,
    payload: CompanyUpdate,
    db: Session = Depends(get_db),
):
    """Update company details."""
    return CompanyService(db).update_company(company_id, payload)


@router.delete("/{company_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_company(
    company_id: int,
    db: Session = Depends(get_db),
):
    """Delete a company and cascade delete all associated people."""
    CompanyService(db).delete_company(company_id)
