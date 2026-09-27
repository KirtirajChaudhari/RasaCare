"""Public live counts for the landing page. Paper figures live in frontend/lib/paperFacts.ts;
anything the app can count itself is counted here instead of being hardcoded."""

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.herb import Herb
from app.models.recipe import Recipe

router = APIRouter()


@router.get("/counts")
def live_counts(db: Session = Depends(get_db)) -> dict[str, int]:
    return {
        "herbs": db.scalar(select(func.count()).select_from(Herb)) or 0,
        "recipes": db.scalar(select(func.count()).select_from(Recipe)) or 0,
    }
