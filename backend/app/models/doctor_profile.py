from sqlalchemy import Column, String, ForeignKey, DateTime, Text, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.database import Base
import uuid
from datetime import datetime


class DoctorProfile(Base):
    __tablename__ = "doctor_profiles"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    name = Column(String, nullable=False)
    gender = Column(String, nullable=True)
    contact_details = Column(Text, nullable=True)

    # Medical qualifications
    ug_degree = Column(String(20), nullable=True)           # BAMS, MBBS, BHMS, BUMS, BSMS, BNYS, BDS, BVSc
    pg_degree = Column(String(20), nullable=True)           # MD, MS, MDS, MCh, DNB, Diploma
    pg_specialisation = Column(String(100), nullable=True)  # e.g. Kayachikitsa, Panchakarma
    university = Column(String(200), nullable=True)
    state_of_registration = Column(String(100), nullable=True)
    registration_number = Column(String(100), nullable=True)

    # Clinic information
    clinic_name = Column(String(200), nullable=True)
    clinic_address = Column(Text, nullable=True)

    profile_complete = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="doctor_profile")
