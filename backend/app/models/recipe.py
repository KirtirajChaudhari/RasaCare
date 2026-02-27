import uuid

from sqlalchemy import Boolean, Column, DateTime, Float, String, Text, text
from sqlalchemy.dialects.postgresql import ARRAY, UUID

from app.database import Base


class Recipe(Base):
    __tablename__ = "recipes"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(Text, nullable=False, unique=True, index=True)
    recipe_type = Column(Text, nullable=True)                        # Meal|Beverage|Decoction|Rasayana|Churna/Blend|Formulation|Food
    dosha_indicated = Column(ARRAY(Text), nullable=False, default=list)   # doshas this preparation benefits
    herbs_used = Column(ARRAY(Text), nullable=False, default=list)
    ingredients = Column(ARRAY(Text), nullable=False, default=list)
    method = Column(Text, nullable=True)
    benefits = Column(Text, nullable=True)
    prep_time = Column(Text, nullable=True)
    serves = Column(Text, nullable=True)
    source = Column(Text, nullable=True)                             # Traditional|AyurGenixAI|AYUSH|Kaggle
    disease_context = Column(ARRAY(Text), nullable=False, default=list)  # diseases this helps (from AyurGenixAI)
    rasa = Column(Text, nullable=True)
    virya = Column(Text, nullable=True)
    vipaka = Column(Text, nullable=True)
    region = Column(Text, nullable=True)
    calories = Column(Float, nullable=True)
    created_at = Column(DateTime, nullable=False, server_default=text("now()"))
