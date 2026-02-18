from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class HerbBase(BaseModel):
    name: str
    link: str | None = None
    preview: str | None = None
    rasa: list[str] = []
    guna: list[str] = []
    virya: str | None = None
    vipaka: str | None = None
    pacify: list[str] = []
    aggravate: list[str] = []
    tridosha: bool = False
    prabhav: list[str] = []


class HerbCreate(HerbBase):
    pass


class HerbResponse(HerbBase):
    id: UUID
    created_at: datetime

    class Config:
        from_attributes = True