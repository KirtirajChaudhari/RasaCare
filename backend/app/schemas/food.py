from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Union
from uuid import UUID

class FoodBase(BaseModel):
    name: str
    category: Optional[str] = None
    calories: Optional[float] = None
    protein: Optional[float] = None
    carbs: Optional[float] = None
    fats: Optional[float] = None
    fiber: Optional[float] = None
    glycemic_index: Optional[float] = None

    rasa: List[str] = []
    guna: List[str] = []
    virya: Optional[str] = None
    vipaka: Optional[str] = None
    dosha_effect: Optional[Dict[str, Union[str, float, int]]] = None
    contraindications: List[str] = []

class FoodCreate(FoodBase):
    pass

class FoodUpdate(FoodBase):
    pass

class FoodInDBBase(FoodBase):
    id: UUID

    class Config:
        from_attributes = True

class Food(FoodInDBBase):
    pass
