from app.database import SessionLocal
from app.models.user import User
from app.core.security import verify_password
import sys

def check_user():
    db = SessionLocal()
    try:
        email = "doctor_test@rasacare.com"
        user = db.query(User).filter(User.email == email).first()
        
        if not user:
            print(f"User {email} NOT FOUND in DB.")
            return

        print(f"User: {user.email}")
        print(f"Hashed Password: {user.hashed_password}")
        
        is_valid = verify_password("testpass", user.hashed_password)
        print(f"Password 'testpass' valid? {is_valid}")
        
    except Exception as e:
        print(f"Error: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    with open("user_debug_output.txt", "w") as f:
        sys.stdout = f
        sys.stderr = f
        check_user()
