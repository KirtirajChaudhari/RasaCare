import os
import sys
from pathlib import Path
from dotenv import load_dotenv

try:
    with open("env_debug.txt", "w") as f:
        f.write("Starting debug script...\n")
        f.write(f"CWD: {os.getcwd()}\n")
        
        # Try to find .env file
        current_dir = Path.cwd()
        env_path = current_dir / ".env"
        f.write(f"Looking for .env at: {env_path}\n")
        f.write(f"File exists: {env_path.exists()}\n")
        
        # Load it
        load_dotenv(env_path)
        
        db_url = os.getenv("DATABASE_URL")
        if db_url:
            f.write(f"DATABASE_URL found: {db_url[:20]}...{db_url[-20:]}\n")
        else:
            f.write("DATABASE_URL NOT found in os.environ\n")

except Exception as e:
    with open("env_debug_crash.txt", "w") as f:
        f.write(str(e))
