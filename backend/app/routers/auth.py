from datetime import timedelta
from typing import Any, Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.api import deps
from app.core import security
from app.core.config import settings
from app.core.supabase_auth import verify_supabase_token
from app.middleware.audit import _write_audit
from app.schemas.token import Token
from app.schemas.user import UserCreate, User
from app.models.user import User as UserModel, UserRole
from app.models.patient import Patient
from app.models.doctor_profile import DoctorProfile
from app.database import get_db

router = APIRouter()


class SupabaseLoginRequest(BaseModel):
    access_token: str
    role: Optional[str] = None


class CheckProviderRequest(BaseModel):
    email: str


def _split_providers(value: Optional[str]) -> set[str]:
    return {p for p in (value or "").split(",") if p}


@router.post("/check-provider")
def check_provider(payload: CheckProviderRequest, db: Session = Depends(get_db)) -> Any:
    """
    Which sign-in methods does this email use? The login form calls it only after a
    password login fails, to tell Google-registered users to use Google instead.
    Trade-off: reveals whether an email is registered (deliberate, requested UX).
    """
    user = db.query(UserModel).filter(func.lower(UserModel.email) == payload.email.strip().lower()).first()
    return {"providers": sorted(_split_providers(user.auth_providers)) if user else []}

@router.post("/login/access-token", response_model=Token)
def login_access_token(
    db: Session = Depends(get_db), form_data: OAuth2PasswordRequestForm = Depends()
) -> Any:
    """
    OAuth2 compatible token login, get an access token for future requests
    """
    user = db.query(UserModel).filter(UserModel.email == form_data.username).first()
    if not user:
        raise HTTPException(status_code=400, detail="Incorrect email or password")
    if not security.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Incorrect email or password")

    requested_role = form_data.scopes[0].upper() if form_data.scopes else None
    if requested_role and requested_role != user.role.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Role mismatch for requested scope",
        )

    patient_code = None
    if user.role == UserRole.PATIENT:
        patient = db.query(Patient).filter(Patient.user_id == user.id).first()
        patient_code = patient.patient_code if patient else None

    profile_needs_update = None
    if user.role == UserRole.DOCTOR:
        dp = db.query(DoctorProfile).filter(DoctorProfile.user_id == user.id).first()
        profile_needs_update = dp is None or not dp.profile_complete

    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    claims = {"role": user.role.value, "email": user.email}
    if patient_code:
        claims["patient_code"] = patient_code
    return {
        "access_token": security.create_access_token(
            user.id, expires_delta=access_token_expires, claims=claims
        ),
        "token_type": "bearer",
        "user_id": user.id,
        "role": user.role,
        "patient_code": patient_code,
        "profile_needs_update": profile_needs_update,
    }


@router.post("/login/supabase", response_model=Token)
def login_with_supabase(
    request: Request,
    payload: SupabaseLoginRequest,
    db: Session = Depends(get_db),
) -> Any:
    """
    Exchange a valid Supabase access token for a RasaCare backend JWT.
    Used by OAuth providers (e.g. Google) where no password is available.
    """
    ip_address = request.client.host if request.client else None
    try:
        claims = verify_supabase_token(payload.access_token)
    except ValueError as e:
        _write_audit(None, None, "LOGIN_FAILURE", "AUTH", None, ip_address)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e))

    email: str = claims.get("email") or ""
    if not email:
        raise HTTPException(status_code=400, detail="Token contains no email claim")

    # Determine role: prefer explicit payload role → token metadata → default patient
    meta_role = (claims.get("user_metadata") or {}).get("role")
    raw_role = (payload.role or meta_role or "PATIENT").upper()
    try:
        user_role = UserRole(raw_role)
    except ValueError:
        user_role = UserRole.PATIENT
    # Role is client-supplied: never let a caller self-assign ADMIN.
    if user_role == UserRole.ADMIN and email.lower() != settings.ADMIN_EMAIL.lower():
        user_role = UserRole.PATIENT

    # Sign-in methods Supabase reports for this account ("email", "google", ...)
    app_meta = claims.get("app_metadata") or {}
    token_providers = set(app_meta.get("providers") or [app_meta.get("provider") or "email"])

    # Upsert: find existing user or create one (OAuth users have no password)
    user = db.query(UserModel).filter(func.lower(UserModel.email) == email.lower()).first()
    if not user:
        import secrets as _secrets
        user = UserModel(
            email=email,
            hashed_password=security.get_password_hash(_secrets.token_hex(32)),
            role=user_role,
            auth_providers=",".join(sorted(token_providers)),
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    else:
        # An existing row keeps its role, so an admin who first signed in as a normal user
        # would stay non-admin: promote when the verified email is the configured admin.
        if user_role == UserRole.ADMIN and user.role != UserRole.ADMIN:
            user.role = UserRole.ADMIN
            db.commit()
        # Union, never shrink: same email may sign in by password and by Google (case 1b).
        merged = _split_providers(user.auth_providers) | token_providers
        if merged != _split_providers(user.auth_providers):
            user.auth_providers = ",".join(sorted(merged))
            db.commit()

    patient_code = None
    if user.role == UserRole.PATIENT:
        patient = db.query(Patient).filter(Patient.user_id == user.id).first()
        patient_code = patient.patient_code if patient else None

    profile_needs_update = None
    if user.role == UserRole.DOCTOR:
        dp = db.query(DoctorProfile).filter(DoctorProfile.user_id == user.id).first()
        profile_needs_update = dp is None or not dp.profile_complete

    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    token_claims = {"role": user.role.value, "email": user.email}
    if patient_code:
        token_claims["patient_code"] = patient_code

    rasacare_token = security.create_access_token(
        user.id, expires_delta=access_token_expires, claims=token_claims
    )
    _write_audit(str(user.id), user.role.value, "LOGIN_SUCCESS", "AUTH", None, ip_address)
    return {
        "access_token": rasacare_token,
        "token_type": "bearer",
        "user_id": user.id,
        "role": user.role,
        "patient_code": patient_code,
        "profile_needs_update": profile_needs_update,
    }

