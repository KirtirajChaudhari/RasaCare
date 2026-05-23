"""
HIPAA PHI audit middleware.

Fires after every response for routes that touch patient health information.
Writes to the `audit_log` table using a separate DB session so audit records
are never rolled back if the main request fails.
"""
from __future__ import annotations

import logging
import re
import uuid
from datetime import datetime, timezone
from typing import Callable

from fastapi import Request, Response
from jose import jwt, JWTError
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from app.core.config import settings
from app.core.security import ALGORITHM
from app.database import SessionLocal
from app.models.phi_audit import PhiAuditLog

logger = logging.getLogger(__name__)

# ── Which route prefixes carry PHI ────────────────────────────────────────────
_PHI_PREFIXES = (
    "/api/v1/patients",
    "/api/v1/diet",
    "/api/v1/ml",
    "/api/v1/clinical",
    "/api/v1/prescriptions",
)

# ── Action mapping: (method, path-pattern) → action label ─────────────────────
# Checked in order; first match wins.
_ACTION_RULES: list[tuple[str, re.Pattern, str]] = [
    # Diet
    ("POST",   re.compile(r"/diet/generate/"),          "GENERATE_DIET"),
    ("GET",    re.compile(r"/diet/jobs/"),              "POLL_DIET_JOB"),
    ("GET",    re.compile(r"/diet/[^/]+/versions"),     "VIEW_DIET_VERSIONS"),
    ("GET",    re.compile(r"/diet/[^/]+/compare"),      "COMPARE_DIET_VERSIONS"),
    ("POST",   re.compile(r"/diet/save-edited"),        "SAVE_DIET_EDIT"),
    ("GET",    re.compile(r"/diet"),                    "VIEW_DIET"),
    # Patients
    ("POST",   re.compile(r"/patients/link"),           "PATIENT_LINKED"),
    ("GET",    re.compile(r"/patients/[^/]+/medical"),  "VIEW_MEDICAL_HISTORY"),
    ("POST",   re.compile(r"/patients/[^/]+/medical"),  "UPDATE_MEDICAL_HISTORY"),
    ("GET",    re.compile(r"/patients/[^/]+/surgical"), "VIEW_SURGICAL_HISTORY"),
    ("POST",   re.compile(r"/patients/[^/]+/surgical"), "UPDATE_SURGICAL_HISTORY"),
    ("GET",    re.compile(r"/patients/[^/]+"),          "VIEW_PATIENT"),
    ("PATCH",  re.compile(r"/patients/[^/]+"),          "UPDATE_PATIENT"),
    ("PUT",    re.compile(r"/patients/[^/]+"),          "UPDATE_PATIENT"),
    ("POST",   re.compile(r"/patients"),                "CREATE_PATIENT"),
    ("GET",    re.compile(r"/patients"),                "LIST_PATIENTS"),
    # ML / Prakriti
    ("POST",   re.compile(r"/ml/prakriti-predict"),     "PRAKRITI_ASSESSMENT"),
    ("GET",    re.compile(r"/ml/"),                     "VIEW_ML"),
    # Clinical
    ("GET",    re.compile(r"/clinical"),                "VIEW_CLINICAL"),
    ("POST",   re.compile(r"/clinical"),                "UPDATE_CLINICAL"),
    # Prescriptions
    ("GET",    re.compile(r"/prescriptions"),           "VIEW_PRESCRIPTION"),
    ("POST",   re.compile(r"/prescriptions"),           "CREATE_PRESCRIPTION"),
]

# UUID segment pattern
_UUID_RE = re.compile(
    r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.IGNORECASE
)

# Resource type derived from path prefix after /api/v1/
_RESOURCE_TYPE_MAP = {
    "patients":      "PATIENT",
    "diet":          "DIET_PLAN",
    "ml":            "ML_INFERENCE",
    "clinical":      "CLINICAL_RECORD",
    "prescriptions": "PRESCRIPTION",
}


def _resolve_action(method: str, path: str) -> str:
    for rule_method, pattern, label in _ACTION_RULES:
        if rule_method == method and pattern.search(path):
            return label
    return f"{method}_REQUEST"


def _extract_resource_type(path: str) -> str:
    # e.g. /api/v1/patients/... → PATIENT
    parts = path.strip("/").split("/")
    # parts[0]=api, parts[1]=v1, parts[2]=<resource>
    segment = parts[2] if len(parts) > 2 else ""
    return _RESOURCE_TYPE_MAP.get(segment, segment.upper())


def _extract_resource_id(path: str) -> str | None:
    m = _UUID_RE.search(path)
    return m.group(0) if m else None


def _decode_actor(authorization: str | None) -> tuple[str | None, str | None]:
    """Return (actor_id, actor_role) from the Bearer token without re-verifying."""
    if not authorization or not authorization.startswith("Bearer "):
        return None, None
    token = authorization[7:]
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[ALGORITHM],
            options={"verify_exp": False},
        )
        return str(payload.get("sub", "")), str(payload.get("role", ""))
    except JWTError:
        return None, None


def _write_audit(
    actor_id: str | None,
    actor_role: str | None,
    action: str,
    resource_type: str,
    resource_id: str | None,
    ip_address: str | None,
) -> None:
    """Write one row to audit_log using an independent session."""
    db = SessionLocal()
    try:
        entry = PhiAuditLog(
            id=uuid.uuid4(),
            actor_id=actor_id,
            actor_role=actor_role,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            ip_address=ip_address,
            timestamp=datetime.now(timezone.utc),
        )
        db.add(entry)
        db.commit()
    except Exception as exc:
        db.rollback()
        logger.warning("[AuditMiddleware] Failed to write audit row: %s", exc)
    finally:
        db.close()


class PhiAuditMiddleware(BaseHTTPMiddleware):
    """
    Logs every PHI-touching request to audit_log after the response is sent.
    Uses BackgroundTasks so audit writes never add latency to the request path.
    """

    def __init__(self, app: ASGIApp) -> None:
        super().__init__(app)

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        path = request.url.path

        # Fast-path: skip non-PHI routes immediately
        if not any(path.startswith(p) for p in _PHI_PREFIXES):
            return await call_next(request)

        # Capture context before awaiting response (headers are immutable after)
        method        = request.method
        authorization = request.headers.get("Authorization")
        ip_address    = request.client.host if request.client else None

        response = await call_next(request)

        # Fire-and-forget: schedule audit write in a background thread
        # so the response is flushed to the client first.
        try:
            import asyncio
            actor_id, actor_role = _decode_actor(authorization)
            action        = _resolve_action(method, path)
            resource_type = _extract_resource_type(path)
            resource_id   = _extract_resource_id(path)

            loop = asyncio.get_event_loop()
            loop.run_in_executor(
                None,
                _write_audit,
                actor_id, actor_role, action, resource_type, resource_id, ip_address,
            )
        except Exception as exc:
            logger.warning("[AuditMiddleware] Scheduling audit write failed: %s", exc)

        return response
