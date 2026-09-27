"""Seed clearly fictional demo patients for talk screenshots (AUDIT.md G1, E5).

Insert-only and idempotent: rows are matched by phone/email and skipped if present. Nothing existing is
updated or deleted. Prescriptions are generated through the normal job path (routers.diet._run_diet_generation),
so they carry the same audit entries and disclaimer as any other plan.

Usage:  python backend/scripts/seed_demo_patients.py
"""

from __future__ import annotations

import secrets
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

DEMO_EMAIL_DOMAIN = "demo.rasacare.invalid"   # .invalid is reserved (RFC 2606): can never be a real inbox

DEMO_DOCTOR = {
    "email": f"demo-doctor@{DEMO_EMAIL_DOMAIN}",
    "name": "Dr. Demo Clinician (DEMO)",
    "registration_number": "DEMO-NOT-REGISTERED",
    "clinic_name": "RasaCare Demo Clinic (fictional)",
}

# Obviously fictional names and +91 90000 0000X numbers.
DEMO_PATIENTS = [
    {
        "key": "ckd",
        "name": "Demo Patient A (CKD-5, milk allergy)",
        "phone": "+91 90000 00001",
        "gender": "Female",
        "age": 58,
        "prakriti": "Kapha",
        "allergies": ["milk"],
        "ckd_stage": 5,
        "medical_conditions": [],
        # The 22+6 engine reads CKD from medical history, not from patients.ckd_stage.
        "medical_histories": [{"condition_code": "CKD_5", "condition_name": "CKD Stage 5", "egfr": 12.0, "severity": "severe"}],
    },
    {
        "key": "prameha",
        "name": "Demo Patient B (Prameha)",
        "phone": "+91 90000 00002",
        "gender": "Male",
        "age": 47,
        "prakriti": "Pitta",
        "allergies": [],
        "ckd_stage": None,
        "medical_conditions": ["PRAMEHA"],
        "medical_histories": [{"condition_code": "T2DM", "condition_name": "Type 2 Diabetes", "hba1c": 8.4, "severity": "moderate"}],
    },
    {
        "key": "vata",
        "name": "Demo Patient C (Vata, no conditions)",
        "phone": "+91 90000 00003",
        "gender": "Female",
        "age": 66,
        "prakriti": "Vata",
        "allergies": [],
        "ckd_stage": None,
        "medical_conditions": [],
        "medical_histories": [],
    },
]


def _unusable_password_hash() -> str:
    from app.core import security
    return security.get_password_hash(secrets.token_hex(32))


def main() -> None:
    import uuid

    import app.services.diet  # noqa: F401  (import order: see AUDIT.md E5 circular-import note)
    from app.database import SessionLocal
    from app.models.diet_plan import DietJob, DietJobStatus
    from app.models.doctor_profile import DoctorProfile
    from app.models.medical_history import MedicalHistory
    from app.models.patient import Patient
    from app.models.user import User, UserRole
    from app.routers.diet import _run_diet_generation
    from app.services.patient_code import generate_unique_patient_code

    db = SessionLocal()
    try:
        doctor = db.query(User).filter(User.email == DEMO_DOCTOR["email"]).first()
        if doctor is None:
            doctor = User(email=DEMO_DOCTOR["email"], hashed_password=_unusable_password_hash(), role=UserRole.DOCTOR)
            db.add(doctor)
            db.flush()
            db.add(DoctorProfile(
                user_id=doctor.id, name=DEMO_DOCTOR["name"], registration_number=DEMO_DOCTOR["registration_number"],
                clinic_name=DEMO_DOCTOR["clinic_name"], profile_complete=True,
            ))
            db.commit()
            print(f"created demo doctor {DEMO_DOCTOR['email']}")

        to_generate: list[str] = []
        for spec in DEMO_PATIENTS:
            if db.query(Patient).filter(Patient.phone == spec["phone"]).first():
                print(f"skip (exists): {spec['name']}")
                continue
            user = User(email=f"demo-{spec['key']}@{DEMO_EMAIL_DOMAIN}", hashed_password=_unusable_password_hash(),
                        role=UserRole.PATIENT)
            db.add(user)
            db.flush()
            patient = Patient(
                user_id=user.id, doctor_id=doctor.id, name=spec["name"], phone=spec["phone"], gender=spec["gender"],
                age=spec["age"], prakriti=spec["prakriti"], allergies=spec["allergies"], ckd_stage=spec["ckd_stage"],
                medical_conditions=spec["medical_conditions"], patient_code=generate_unique_patient_code(db),
                notes="Fictional demo patient seeded by scripts/seed_demo_patients.py",
            )
            db.add(patient)
            db.flush()
            for mh in spec["medical_histories"]:
                db.add(MedicalHistory(patient_id=patient.id, is_active=True, **mh))
            db.commit()
            to_generate.append(str(patient.id))
            print(f"created {spec['name']} ({patient.patient_code})")

        for patient_id in to_generate:
            job = DietJob(patient_id=uuid.UUID(patient_id), doctor_id=doctor.id, status=DietJobStatus.PENDING)
            db.add(job)
            db.commit()
            _run_diet_generation(str(job.id), patient_id, str(doctor.id))
            db.refresh(job)
            print(f"plan for {patient_id}: {job.status.value}{' - ' + job.error if job.error else ''}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
