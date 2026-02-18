import random
from sqlalchemy.orm import Session
from app.models.patient import Patient

PREFIX = "RC"
CODE_LENGTH = 6


def generate_unique_patient_code(db: Session) -> str:
    """Generate a short human-readable patient code like RC-482917."""
    while True:
        code = f"{PREFIX}-{random.randint(100000, 999999)}"
        exists = db.query(Patient).filter(Patient.patient_code == code).first()
        if not exists:
            return code
