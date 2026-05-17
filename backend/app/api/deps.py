from typing import Generator, Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from pydantic import ValidationError
from sqlalchemy.orm import Session
from app.models.user import User as UserModel, UserRole
from app.schemas.token import TokenData
from app.core import security
from app.core.config import settings
from app.database import get_db

reusable_oauth2 = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_STR}/login/access-token"
)

def get_current_user(
    db: Session = Depends(get_db), token: str = Depends(reusable_oauth2)
) -> UserModel:
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[security.ALGORITHM]
        )
        token_data = TokenData(
            id=payload.get("sub"),
            role=payload.get("role"),
            patient_code=payload.get("patient_code"),
            email=payload.get("email"),
        )
    except (JWTError, ValidationError):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Could not validate credentials",
        )
    user = db.query(UserModel).filter(UserModel.id == token_data.id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


def get_current_active_user(
    current_user: UserModel = Depends(get_current_user),
) -> UserModel:
    if not getattr(current_user, "is_active", True):
        raise HTTPException(status_code=400, detail="Inactive user account")
    return current_user


def require_admin(
    current_user: UserModel = Depends(get_current_active_user),
) -> UserModel:
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user


def require_doctor_or_admin(
    current_user: UserModel = Depends(get_current_active_user),
) -> UserModel:
    if current_user.role not in (UserRole.DOCTOR, UserRole.ADMIN):
        raise HTTPException(status_code=403, detail="Doctor or admin access required")
    return current_user
