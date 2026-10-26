from typing import List, Optional
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.schemas.person import PersonCreate, PersonUpdate, PersonRead, PersonDetailRead
from backend.app.services.person_service import PersonService

router = APIRouter(prefix="/people", tags=["People"])


@router.get("", response_model=List[PersonRead])
def list_people(
    skip: int = 0,
    limit: int = 50,
    company_id: Optional[int] = None,
    db: Session = Depends(get_db),
):
    """List all people with optional company filter and pagination."""
    return PersonService(db).list_people(skip=skip, limit=limit, company_id=company_id)


@router.post("", response_model=PersonRead, status_code=status.HTTP_201_CREATED)
def create_person(
    payload: PersonCreate,
    db: Session = Depends(get_db),
):
    """Create a new person with profile URL and composite identity uniqueness checks."""
    return PersonService(db).create_person(payload)


@router.get("/{person_id}", response_model=PersonRead)
def get_person(
    person_id: int,
    db: Session = Depends(get_db),
):
    """Retrieve a person by ID."""
    return PersonService(db).get_person(person_id)


@router.get("/{person_id}/detail", response_model=PersonDetailRead)
def get_person_detail(
    person_id: int,
    db: Session = Depends(get_db),
):
    """Retrieve full lead details including evidentiary sources and snippets."""
    return PersonService(db).get_person(person_id)


@router.put("/{person_id}", response_model=PersonRead)
def update_person(
    person_id: int,
    payload: PersonUpdate,
    db: Session = Depends(get_db),
):
    """Update a person's information."""
    return PersonService(db).update_person(person_id, payload)


@router.delete("/{person_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_person(
    person_id: int,
    db: Session = Depends(get_db),
):
    """Delete a person."""
    PersonService(db).delete_person(person_id)
