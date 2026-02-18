import uuid

from sqlalchemy import Boolean, Column, DateTime, String, Text, text
from sqlalchemy.dialects.postgresql import ARRAY, UUID

from app.database import Base


class Herb(Base):
    __tablename__ = "herbs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(Text, nullable=False, unique=True, index=True)
    link = Column(Text, nullable=True)
    preview = Column(Text, nullable=True)
    rasa = Column(ARRAY(Text), nullable=False, default=list)
    guna = Column(ARRAY(Text), nullable=False, default=list)
    virya = Column(Text, nullable=True)
    vipaka = Column(Text, nullable=True)
    pacify = Column(ARRAY(Text), nullable=False, default=list)
    aggravate = Column(ARRAY(Text), nullable=False, default=list)
    tridosha = Column(Boolean, nullable=False, default=False)
    prabhav = Column(ARRAY(Text), nullable=False, default=list)
    created_at = Column(DateTime, nullable=False, server_default=text("now()"))