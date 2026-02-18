import sys
import traceback
import datetime

if __name__ == "__main__":
    try:
        from app.database import engine
        from sqlalchemy import text
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1"))
            with open("db_success.log", "w") as f:
                f.write(f"Database connection successful: {result.scalar()}")
            print("SUCCESS: Connection established.")
    except Exception as e:
        with open("db_error.log", "a") as f:
            f.write(f"\n--- {datetime.datetime.now()} ---\n")
            f.write(traceback.format_exc())
            f.write(str(e))
        print("FAILURE: See db_error.log")
        sys.exit(1)
