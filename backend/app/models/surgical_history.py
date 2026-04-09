"""
Surgical history model — one row per surgery per patient.

Post-surgical states (cholecystectomy, bariatric, nephrectomy, etc.)
have major dietary implications handled by clinical_constraints.py.
"""

from sqlalchemy import Column, String, Float, ForeignKey, Text, JSON, DateTime, Date, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.database import Base
import uuid
from datetime import datetime


class SurgicalHistory(Base):
    __tablename__ = "surgical_histories"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id = Column(
        UUID(as_uuid=True),
        ForeignKey("patients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # ── Surgery identity ─────────────────────────────────────────────────────
    surgery_code = Column(
        String,
        nullable=False,
        index=True,
        comment="Standardised code, e.g. CHOLECYSTECTOMY, BARIATRIC_SLEEVE, NEPHRECTOMY",
    )
    surgery_name = Column(
        String,
        nullable=False,
        comment="Human-readable label, e.g. 'Laparoscopic Cholecystectomy'",
    )
    surgery_type = Column(
        String,
        nullable=True,
        comment="Sub-type when relevant, e.g. 'sleeve' / 'rygb' for bariatric",
    )

    # ── Timing ───────────────────────────────────────────────────────────────
    surgery_date = Column(Date, nullable=True)
    months_post_op = Column(
        Float,
        nullable=True,
        comment="Auto-derived or manually entered months since surgery",
    )

    # ── Clinical context ─────────────────────────────────────────────────────
    complications = Column(
        JSON,
        default=[],
        comment='Post-op complications, e.g. ["dumping_syndrome","bile_reflux"]',
    )
    current_status = Column(
        String,
        nullable=True,
        comment="acute_recovery | stable | chronic_adaptation",
    )

    # ── Metadata ─────────────────────────────────────────────────────────────
    is_active = Column(Boolean, default=True, nullable=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    patient = relationship("Patient", back_populates="surgical_histories")
