from sqlalchemy import Column, String, Float, JSON, Text
from sqlalchemy.dialects.postgresql import UUID
from app.database import Base
import uuid

class Food(Base):
    __tablename__ = "foods"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, unique=True, index=True, nullable=False)
    category = Column(String, index=True)
    calories = Column(Float)
    protein = Column(Float)
    carbs = Column(Float)
    fats = Column(Float)
    fiber = Column(Float)
    glycemic_index = Column(Float, nullable=True)
    sodium_mg = Column(Float, nullable=True)
    potassium_mg = Column(Float, nullable=True)
    phosphorus_mg = Column(Float, nullable=True)
    calcium_mg = Column(Float, nullable=True)
    iron_mg = Column(Float, nullable=True)

    # Ayurvedic attributes
    rasa = Column(JSON, default=[])  # Sweet, Sour, etc.
    guna = Column(JSON, default=[])  # Light, Heavy, etc.
    virya = Column(String, nullable=True)  # Heating/Cooling
    vipaka = Column(String, nullable=True)  # Post-digestive effect
    dosha_effect = Column(JSON, default={})  # { "Vata": "decrease", "Pitta": "increase" }
    contraindications = Column(JSON, default=[])
    pathya_for = Column(JSON, default=[])    # condition codes where food is Pathya
    apathya_for = Column(JSON, default=[])   # condition codes where food is Apathya
