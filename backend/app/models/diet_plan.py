from sqlalchemy import Column, String, ForeignKey, DateTime, JSON, Enum, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.database import Base
import uuid
from datetime import datetime
import enum

class DietPlanStatus(str, enum.Enum):
    DRAFT = "draft"
    PRESCRIBED = "prescribed"

class DietPlan(Base):
    __tablename__ = "diet_plans"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id = Column(UUID(as_uuid=True), ForeignKey("patients.id"), nullable=False)
    doctor_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    status = Column(Enum(DietPlanStatus), default=DietPlanStatus.DRAFT)

    # Relationships
    patient = relationship("Patient", back_populates="diet_plans")
    doctor = relationship("User", back_populates="diet_plans")
    versions = relationship("DietPlanVersion", back_populates="diet_plan", cascade="all, delete-orphan")

class DietPlanVersion(Base):
    __tablename__ = "diet_plan_versions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    diet_plan_id = Column(UUID(as_uuid=True), ForeignKey("diet_plans.id"), nullable=False)
    version_number = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Store the actual plan data
    meal_plan = Column(JSON, nullable=False)
    nutritional_summary = Column(JSON, nullable=True)
    ayurvedic_analysis = Column(JSON, nullable=True)
    warnings = Column(JSON, default=[])

    diet_plan = relationship("DietPlan", back_populates="versions")


class DietJobStatus(str, enum.Enum):
    PENDING  = "pending"
    RUNNING  = "running"
    COMPLETE = "complete"
    FAILED   = "failed"


class DietJob(Base):
    __tablename__ = "diet_jobs"

    id         = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id = Column(UUID(as_uuid=True), ForeignKey("patients.id"), nullable=False)
    doctor_id  = Column(UUID(as_uuid=True), ForeignKey("users.id"),    nullable=False)
    status     = Column(Enum(DietJobStatus), default=DietJobStatus.PENDING, nullable=False)
    result     = Column(JSON,  nullable=True)
    error      = Column(Text,  nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
