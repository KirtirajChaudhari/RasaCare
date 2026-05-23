from sqlalchemy import Column, String, DateTime
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.database import Base
import uuid
from datetime import datetime


class PhiAuditLog(Base):
    """HIPAA PHI access audit log — maps to the audit_log table created in Supabase."""
    __tablename__ = "audit_log"

    id            = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    actor_id      = Column(String, nullable=True)
    actor_role    = Column(String, nullable=True)
    action        = Column(String, nullable=False)
    resource_type = Column(String, nullable=True)
    resource_id   = Column(String, nullable=True)
    ip_address    = Column(String, nullable=True)
    timestamp     = Column(DateTime(timezone=True), nullable=True)
    extra_data    = Column(JSONB, nullable=True)
