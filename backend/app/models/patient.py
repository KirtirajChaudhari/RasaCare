from sqlalchemy import Column, String, Integer, ForeignKey, Text, JSON, DateTime, Date, Boolean, Float
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.orm import relationship
from app.database import Base
import uuid
from datetime import datetime

class Patient(Base):
    __tablename__ = "patients"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    doctor_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    name = Column(String, nullable=False)
    age = Column(Integer)
    dob = Column(Date, nullable=True)
    gender = Column(String)
    phone = Column(String, nullable=False, unique=True, index=True)
    prakriti = Column(String)  # Vata, Pitta, Kapha, or combinations
    vikriti = Column(String, nullable=True)
    allergies = Column(JSON, default=[])
    conditions = Column(JSON, default=[])
    lifestyle = Column(Text, nullable=True)
    agni = Column(String, nullable=True)
    notes = Column(Text, nullable=True)
    dietary_preference   = Column(Text, nullable=True)
    food_restrictions    = Column(ARRAY(Text), nullable=True)
    medications          = Column(ARRAY(Text), nullable=True)
    pregnancy_status     = Column(Boolean, default=False)
    is_lactating         = Column(Boolean, default=False)
    ckd_stage            = Column(Integer, nullable=True)
    hba1c                = Column(Float, nullable=True)
    is_immunocompromised = Column(Boolean, default=False)
    medical_conditions   = Column(ARRAY(Text), nullable=True, default=list)
    patient_code = Column(String, nullable=False, unique=True, index=True)
    last_visit = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    doctor = relationship("User", back_populates="patients", foreign_keys=[doctor_id])
    account = relationship("User", back_populates="patient_profile", foreign_keys=[user_id])
    diet_plans = relationship("DietPlan", back_populates="patient")
    medical_histories = relationship("MedicalHistory", back_populates="patient", cascade="all, delete-orphan")
    surgical_histories = relationship("SurgicalHistory", back_populates="patient", cascade="all, delete-orphan")
