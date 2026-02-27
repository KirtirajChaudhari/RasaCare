from sqlalchemy import Column, String, Integer, Float, Date, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from app.database import Base
import uuid
from datetime import datetime


class AdherenceLog(Base):
    __tablename__ = "adherence_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id = Column(UUID(as_uuid=True), ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    date = Column(Date, nullable=False)
    water_intake = Column(Float, default=0)
    bowel_movement = Column(String, default="Normal")
    mood = Column(String, default="Good")
    sleep_quality = Column(Integer, default=7)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
