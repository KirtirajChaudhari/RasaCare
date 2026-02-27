"""
Audit logging helper — call from any router to record actions.
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.audit_logger import AuditLog


def log_action(
    db: Session,
    *,
    user_id: UUID | str | None,
    action: str,
    details: dict[str, Any] | None = None,
) -> AuditLog:
    """Persist a single audit entry and return it."""
    entry = AuditLog(
        user_id=str(user_id) if user_id else None,
        action=action,
        details=details or {},
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry
