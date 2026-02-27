"""
Audit log endpoints — read-only for doctors/admins.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.database import get_db
from app.api import deps
from app.models.user import User
from app.models.audit_logger import AuditLog

router = APIRouter()


# ── Schemas ──────────────────────────────────────────────────────────────────

class AuditLogOut(BaseModel):
    id: str
    user_id: str | None
    action: str
    timestamp: datetime
    details: dict | None

    class Config:
        from_attributes = True

    @classmethod
    def from_orm_row(cls, row: AuditLog) -> "AuditLogOut":
        return cls(
            id=str(row.id),
            user_id=str(row.user_id) if row.user_id else None,
            action=row.action,
            timestamp=row.timestamp,
            details=row.details,
        )


# ── Endpoints ────────────────────────────────────────────────────────────────

@router.get("/logs", response_model=list[AuditLogOut])
def list_audit_logs(
    action: Optional[str] = Query(None, description="Filter by action name"),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_user),
):
    """
    Return audit log entries (newest first).
    Only doctors / admins should call this.
    """
    query = db.query(AuditLog).order_by(desc(AuditLog.timestamp))

    if action:
        query = query.filter(AuditLog.action == action)

    rows = query.offset(offset).limit(limit).all()
    return [AuditLogOut.from_orm_row(r) for r in rows]
