from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class RecipeBase(BaseModel):
    name: str
    recipe_type: str | None = None
    dosha_indicated: list[str] = []
    herbs_used: list[str] = []
    ingredients: list[str] = []
    method: str | None = None
    benefits: str | None = None
    prep_time: str | None = None
    serves: str | None = None
    source: str | None = None
    disease_context: list[str] = []
    rasa: str | None = None
    virya: str | None = None
    vipaka: str | None = None
    region: str | None = None
    calories: float | None = None


class RecipeCreate(RecipeBase):
    pass


class RecipeResponse(RecipeBase):
    id: UUID
    created_at: datetime

    class Config:
        from_attributes = True
