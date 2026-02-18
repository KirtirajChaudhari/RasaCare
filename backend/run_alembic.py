import subprocess
import sys
import os

def run_alembic():
    with open("alembic_output.txt", "w") as f:
        f.write(f"Python executable: {sys.executable}\n")
        try:
            # Run revision first
            f.write("Running revision...\n")
            result_rev = subprocess.run(
                [sys.executable, "-m", "alembic", "revision", "--autogenerate", "-m", "Initial_migration"],
                capture_output=True,
                text=True
            )
            f.write(f"REVISION STDOUT:\n{result_rev.stdout}\n")
            f.write(f"REVISION STDERR:\n{result_rev.stderr}\n")
            
            if result_rev.returncode != 0:
                f.write("Revision failed.\n")
                return

            # Run upgrade
            f.write("Running upgrade...\n")
            result_upgrade = subprocess.run(
                [sys.executable, "-m", "alembic", "upgrade", "head"],
                capture_output=True,
                text=True
            )
            f.write(f"UPGRADE STDOUT:\n{result_upgrade.stdout}\n")
            f.write(f"UPGRADE STDERR:\n{result_upgrade.stderr}\n")
            
        except Exception as e:
            f.write(f"Script failed: {e}\n")

if __name__ == "__main__":
    run_alembic()
