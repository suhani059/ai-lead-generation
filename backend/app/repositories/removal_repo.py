from typing import List, Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy import select
from backend.app.models.removal_request import RemovalRequest


class RemovalRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, request: RemovalRequest) -> RemovalRequest:
        self.db.add(request)
        self.db.commit()
        self.db.refresh(request)
        return request

    def list(self, skip: int = 0, limit: int = 50) -> List[RemovalRequest]:
        stmt = select(RemovalRequest).offset(skip).limit(limit)
        return list(self.db.scalars(stmt).all())
