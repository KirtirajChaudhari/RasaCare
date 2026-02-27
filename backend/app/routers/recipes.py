from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, or_
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import cast, Text

from app.database_async import get_async_db
from app.models.recipe import Recipe
from app.schemas.recipe import RecipeResponse

router = APIRouter()


@router.get("/", response_model=list[RecipeResponse])
async def read_recipes(
    skip: int = 0,
    limit: int = 500,
    recipe_type: str | None = Query(default=None),
    dosha: str | None = Query(default=None),
    source: str | None = Query(default=None),
    db: AsyncSession = Depends(get_async_db),
):
    stmt = select(Recipe)

    if recipe_type:
        stmt = stmt.where(Recipe.recipe_type.ilike(f"%{recipe_type}%"))

    if dosha:
        stmt = stmt.where(Recipe.dosha_indicated.any(dosha))  # type: ignore[arg-type]

    if source:
        stmt = stmt.where(Recipe.source.ilike(f"%{source}%"))

    stmt = stmt.order_by(Recipe.name.asc()).offset(skip).limit(limit)
    result = await db.execute(stmt)
    return result.scalars().all()


@router.get("/search", response_model=list[RecipeResponse])
async def search_recipes(
    q: str = Query(..., min_length=1),
    skip: int = 0,
    limit: int = 200,
    db: AsyncSession = Depends(get_async_db),
):
    """Search recipes by name, herbs, benefits, or disease context."""
    stmt = (
        select(Recipe)
        .where(
            or_(
                Recipe.name.ilike(f"%{q}%"),
                Recipe.benefits.ilike(f"%{q}%"),
                Recipe.herbs_used.cast(Text).ilike(f"%{q}%"),
                Recipe.disease_context.cast(Text).ilike(f"%{q}%"),
            )
        )
        .order_by(Recipe.name.asc())
        .offset(skip)
        .limit(limit)
    )
    result = await db.execute(stmt)
    return result.scalars().all()


@router.get("/types", response_model=list[str])
async def get_recipe_types(db: AsyncSession = Depends(get_async_db)):
    """Return list of distinct recipe types."""
    from sqlalchemy import func, distinct
    stmt = select(distinct(Recipe.recipe_type)).where(Recipe.recipe_type.isnot(None)).order_by(Recipe.recipe_type)
    result = await db.execute(stmt)
    return [row for row in result.scalars().all() if row]


@router.get("/{recipe_id}", response_model=RecipeResponse)
async def get_recipe(
    recipe_id: UUID,
    db: AsyncSession = Depends(get_async_db),
):
    stmt = select(Recipe).where(Recipe.id == recipe_id)
    result = await db.execute(stmt)
    recipe = result.scalar_one_or_none()
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    return recipe
