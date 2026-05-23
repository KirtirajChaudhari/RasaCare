from fastapi import APIRouter, Header, HTTPException, Depends
from sqlalchemy.orm import Session
import uuid
from app.database import get_db
from app.models.user import User, UserRole
from app.core.config import settings

router = APIRouter(prefix="/internal", tags=["internal"])


@router.post("/sync-user")
def sync_user(
    payload: dict,
    x_webhook_secret: str = Header(None),
    db: Session = Depends(get_db),
):
    if not settings.INTERNAL_WEBHOOK_SECRET or x_webhook_secret != settings.INTERNAL_WEBHOOK_SECRET:
        raise HTTPException(status_code=403, detail="Forbidden")

    record = payload.get("record", {})
    email = record.get("email")
    user_id = record.get("id")
    raw_meta = record.get("raw_user_meta_data") or {}
    role_str = raw_meta.get("role", "PATIENT").upper()

    if not email or not user_id:
        return {"status": "skipped", "reason": "missing email or id"}

    if db.query(User).filter(User.email == email).first():
        return {"status": "skipped", "reason": "user already exists"}

    try:
        role = UserRole(role_str) if role_str in UserRole._value2member_map_ else UserRole.PATIENT
    except (ValueError, AttributeError):
        role = UserRole.PATIENT

    new_user = User(
        id=uuid.UUID(user_id),
        email=email,
        hashed_password="supabase_managed",
        role=role,
    )
    db.add(new_user)
    db.commit()
    return {"status": "created", "email": email, "role": role.value}
