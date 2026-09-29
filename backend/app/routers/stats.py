"""Public live counts for the landing page. Paper figures live in frontend/lib/paperFacts.ts;
anything the app can count itself is counted here instead of being hardcoded."""

import time

from fastapi import APIRouter, Depends, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.herb import Herb
from app.models.recipe import Recipe

router = APIRouter()

_TTL_SECONDS = 300
_cache: tuple[float, dict[str, int]] | None = None  # ponytail: per-process, fine for one instance


@router.get("/counts")
def live_counts(response: Response, db: Session = Depends(get_db)) -> dict[str, int]:
    global _cache
    response.headers["Cache-Control"] = f"public, max-age={_TTL_SECONDS}"
    if _cache and time.monotonic() - _cache[0] < _TTL_SECONDS:
        return _cache[1]
    counts = {
        "herbs": db.scalar(select(func.count()).select_from(Herb)) or 0,
        "recipes": db.scalar(select(func.count()).select_from(Recipe)) or 0,
    }
    _cache = (time.monotonic(), counts)
    return counts
