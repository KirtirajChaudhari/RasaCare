from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database_async import get_async_db
from app.models.herb import Herb
from app.schemas.herb import HerbResponse

router = APIRouter()


@router.get("/", response_model=list[HerbResponse])
async def read_herbs(
    skip: int = Query(0, ge=0),
    limit: int = Query(1000, ge=1, le=2000),
    db: AsyncSession = Depends(get_async_db),
):
    stmt = select(Herb).order_by(Herb.name.asc()).offset(skip).limit(limit)
    result = await db.execute(stmt)
    return result.scalars().all()


@router.get("/search", response_model=list[HerbResponse])
async def search_herbs(
    q: str = Query(..., min_length=1),
    skip: int = Query(0, ge=0),
    limit: int = Query(1000, ge=1, le=2000),
    db: AsyncSession = Depends(get_async_db),
):
    stmt = (
        select(Herb)
        .where(Herb.name.ilike(f"%{q}%"))
        .order_by(Herb.name.asc())
        .offset(skip)
        .limit(limit)
    )
    result = await db.execute(stmt)
    return result.scalars().all()


@router.get("/{herb_id}", response_model=HerbResponse)
async def get_herb(
    herb_id: UUID,
    db: AsyncSession = Depends(get_async_db),
):
    stmt = select(Herb).where(Herb.id == herb_id)
    result = await db.execute(stmt)
    herb = result.scalar_one_or_none()
    if not herb:
        raise HTTPException(status_code=404, detail="Herb not found")
    return herb