from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.user import User
from app.models.patient import Patient
from app.models.food import Food
from app.core.security import get_password_hash
import uuid

def seed_data():
    db = SessionLocal()
    try:
        # 1. Create Doctor
        doctor_email = "doctor_test@rasacare.com"
        doctor = db.query(User).filter(User.email == doctor_email).first()
        if not doctor:
            doctor = User(
                email=doctor_email,
                hashed_password=get_password_hash("testpass"),
                role="doctor"
            )
            db.add(doctor)
            db.commit()
            db.refresh(doctor)
            print(f"Created Doctor: {doctor.id}")
        else:
            doctor.hashed_password = get_password_hash("testpass")
            db.commit()
            print(f"Doctor exists, password reset: {doctor.id}")

        # 2. Create Patient User & Profile
        patient_email = "patient_pitta@rasacare.com"
        patient_user = db.query(User).filter(User.email == patient_email).first()
        if not patient_user:
            patient_user = User(
                email=patient_email,
                hashed_password=get_password_hash("testpass"),
                role="patient"
            )
            db.add(patient_user)
            db.commit()
            db.refresh(patient_user)
        
        patient_name = "Pitta Test Patient"
        patient = db.query(Patient).filter(Patient.user_id == patient_user.id).first()
        if not patient:
            patient = Patient(
                user_id=patient_user.id,
                name=patient_name,
                age=30,
                doctor_id=doctor.id,
                prakriti="Pitta",
                allergies=[],
                conditions=[],
                patient_code="PT-PITTA-01",
                phone="555-0101"
            )
            db.add(patient)
            db.commit()
            db.refresh(patient)
            print(f"Created Patient: {patient.id}")
        else:
             print(f"Patient exists: {patient.id}")

        # 3. Create Sample Foods
        # Sweet/Cooling -> Good for Pitta
        foods = [
            Food(name="Rice", virya="Cold", rasa=["Sweet"], calories=130),
            Food(name="Milk", virya="Cold", rasa=["Sweet"], calories=42),
            Food(name="Ghee", virya="Cold", rasa=["Sweet"], calories=900),
            # Hot/Pungent -> Bad for Pitta
            Food(name="Chili Pepper", virya="Hot", rasa=["Pungent"], calories=40),
            Food(name="Mustard Oil", virya="Hot", rasa=["Pungent"], calories=884),
            # Incompatible Pair
            Food(name="Fish", virya="Hot", rasa=["Sweet"], calories=206),
        ]
        
        for f in foods:
            exists = db.query(Food).filter(Food.name == f.name).first()
            if not exists:
                db.add(f)
        db.commit()
        print("Seeded Foods")
        
        return str(patient.id), str(doctor.id)

    except Exception as e:
        print(f"Error: {e}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    import sys
    with open("seed_output.txt", "w") as f:
        sys.stdout = f
        sys.stderr = f
        try:
            seed_data()
        except Exception:
            import traceback
            traceback.print_exc()
