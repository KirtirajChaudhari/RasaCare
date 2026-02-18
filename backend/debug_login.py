from app.database import SessionLocal
from app.models.user import User
from app.core.security import verify_password, get_password_hash
import sys

def debug_login():
    db = SessionLocal()
    try:
        email = "doctor_test@rasacare.com"
        password = "testpass"
        user = db.query(User).filter(User.email == email).first()
        
        if not user:
            print(f"User {email} NOT FOUND.")
            return

        print(f"User ID: {user.id}")
        print(f"Hashed Password in DB: {user.hashed_password}")
        
        # Test verification
        print(f"Verifying '{password}' against DB hash...")
        is_valid = verify_password(password, user.hashed_password)
        print(f"Result: {is_valid}")
        
        # Test generation and verification locally
        print("Testing local hash/verify cycle...")
        new_hash = get_password_hash(password)
        print(f"New Hash: {new_hash}")
        print(f"Verify New Hash: {verify_password(password, new_hash)}")
        
    except Exception as e:
        print(f"Error: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    with open("debug_login_output.txt", "w") as f:
        sys.stdout = f
        sys.stderr = f
        debug_login()
