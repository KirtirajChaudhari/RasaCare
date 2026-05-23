from typing import Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.api import deps
from app.models.food import Food
from app.models.user import User, UserRole
from app.schemas.food import Food as FoodSchema, FoodCreate
from app.database import get_db
from app.services.diet.repository import invalidate_food_cache

router = APIRouter()

@router.get("", response_model=List[FoodSchema])
def read_foods(
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
    q: Optional[str] = None,
    current_user: User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Retrieve foods. Search by name if 'q' is provided.
    """
    query = db.query(Food)
    if q:
        query = query.filter(Food.name.ilike(f"%{q}%"))
    foods = query.offset(skip).limit(limit).all()
    return foods

@router.post("", response_model=FoodSchema)
def create_food(
    *,
    db: Session = Depends(get_db),
    food_in: FoodCreate,
    current_user: User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Create new food. Admin only.
    """
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    food = Food(**food_in.dict())
    db.add(food)
    db.commit()
    db.refresh(food)
    invalidate_food_cache()
    return food
