"""
Medical history model — one row per active condition per patient.

Conditions from V3.txt are tracked here with severity, lab markers,
and an optional link to a standardised condition_code (see constants/condition_codes.py).
"""

from sqlalchemy import Column, String, Float, ForeignKey, Text, JSON, DateTime, Date, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.database import Base
import uuid
from datetime import datetime


class MedicalHistory(Base):
    __tablename__ = "medical_histories"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id = Column(
        UUID(as_uuid=True),
        ForeignKey("patients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # ── Condition identity ───────────────────────────────────────────────────
    condition_code = Column(
        String,
        nullable=False,
        index=True,
        comment="Standardised code, e.g. T2DM, HTN, CKD_3, GOUT (see ConditionCode enum)",
    )
    condition_name = Column(
        String,
        nullable=False,
        comment="Human-readable label, e.g. 'Type 2 Diabetes Mellitus'",
    )

    # ── Severity / staging ───────────────────────────────────────────────────
    severity = Column(
        String,
        nullable=True,
        comment="mild | moderate | severe, or stage for CKD (1-5)",
    )

    # ── Key clinical markers ─────────────────────────────────────────────────
    # Store only the values that directly drive diet constraints.
    hba1c = Column(Float, nullable=True, comment="HbA1c % — diabetes control marker")
    egfr = Column(Float, nullable=True, comment="eGFR mL/min — CKD staging")
    bmi = Column(Float, nullable=True, comment="BMI kg/m² — obesity/metabolic")
    bp_systolic = Column(Float, nullable=True, comment="Systolic BP mmHg")
    bp_diastolic = Column(Float, nullable=True, comment="Diastolic BP mmHg")
    cholesterol_total = Column(Float, nullable=True, comment="Total cholesterol mg/dL")
    cholesterol_ldl = Column(Float, nullable=True, comment="LDL mg/dL")
    cholesterol_hdl = Column(Float, nullable=True, comment="HDL mg/dL")
    triglycerides = Column(Float, nullable=True, comment="Triglycerides mg/dL")
    uric_acid = Column(Float, nullable=True, comment="Uric acid mg/dL — gout marker")
    creatinine = Column(Float, nullable=True, comment="Serum creatinine mg/dL")
    tsh = Column(Float, nullable=True, comment="TSH mIU/L — thyroid marker")

    # ── Extra structured data ────────────────────────────────────────────────
    lab_values = Column(
        JSON,
        default={},
        comment="Overflow for any lab value not in a dedicated column",
    )

    # ── Metadata ─────────────────────────────────────────────────────────────
    diagnosed_on = Column(Date, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    patient = relationship("Patient", back_populates="medical_histories")
