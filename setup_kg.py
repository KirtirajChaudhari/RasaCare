#!/usr/bin/env python3
"""
RasaCare Knowledge Graph Setup Guide
====================================
Helps you set up Neo4j Desktop and initialize the Ayurvedic knowledge graph.
"""

import subprocess
import sys
import time
import webbrowser
from pathlib import Path
from neo4j import GraphDatabase
from neo4j.exceptions import ServiceUnavailable, AuthError

def check_neo4j_running(uri="bolt://localhost:7687", user="neo4j", password="rasacare"):
    """Check if Neo4j is running and accessible."""
    try:
        driver = GraphDatabase.driver(uri, auth=(user, password), connection_timeout=3)
        driver.verify_connectivity()
        driver.close()
        return True
    except Exception:
        return False

def print_header(text):
    """Print formatted header."""
    print("\n" + "=" * 80)
    print(f"  {text}")
    print("=" * 80 + "\n")

def step_1_check_installed():
    """Step 1: Check if Neo4j Desktop is installed."""
    print_header("STEP 1: Checking Neo4j Desktop Installation")

    neo4j_paths = [
        r"C:\Program Files\Neo4j Desktop",
        r"C:\Program Files\Neo4j Desktop 2",
        Path.home() / "AppData" / "Local" / "Neo4j Desktop",
    ]

    found = False
    for path in neo4j_paths:
        if Path(path).exists():
            print(f"✓ Found Neo4j Desktop at: {path}")
            found = True
            break

    if not found:
        print("✗ Neo4j Desktop not found!")
        print("\nDownload and install from: https://neo4j.com/download/")
        print("Then run this script again.")
        return False

    return True

def step_2_check_running():
    """Step 2: Check if Neo4j is currently running."""
    print_header("STEP 2: Checking if Neo4j is Running")

    if check_neo4j_running():
        print("✓ Neo4j is already running at bolt://localhost:7687")
        print("  Status: Ready for initialization")
        return True
    else:
        print("✗ Neo4j is NOT running")
        print("\nTo start Neo4j:")
        print("  1. Open Neo4j Desktop (Start menu or Program Files)")
        print("  2. Click the database or create one if needed")
        print("  3. Click 'Start' button")
        print("  4. Wait 10-15 seconds for startup")
        print("  5. Run this script again")
        print("\nOr open Neo4j Desktop now? (Press ENTER to open)")
        input()

        try:
            subprocess.Popen([r"C:\Program Files\Neo4j Desktop 2\Neo4j Desktop.exe"])
            print("\nNeo4j Desktop opened. Please start a database, then press ENTER here...")
            input()

            # Wait a bit for Neo4j to start
            print("Waiting for Neo4j to start (10 seconds)...", end="", flush=True)
            for i in range(10):
                time.sleep(1)
                print(".", end="", flush=True)
            print(" Done!")

            if check_neo4j_running():
                print("✓ Neo4j is now running!")
                return True
        except Exception as e:
            print(f"Could not open Neo4j Desktop: {e}")
            return False

    return False

def step_3_initialize_kg():
    """Step 3: Initialize the knowledge graph."""
    print_header("STEP 3: Initializing Knowledge Graph")

    print("Running: python backend/scripts/init_kg.py")
    print("-" * 80)

    try:
        result = subprocess.run(
            [sys.executable, "backend/scripts/init_kg.py"],
            cwd=Path(__file__).parent,
            capture_output=False
        )

        if result.returncode == 0:
            print("-" * 80)
            print("\n✓ Knowledge Graph initialized successfully!")
            return True
        else:
            print("-" * 80)
            print("\n✗ Knowledge Graph initialization failed")
            print(f"Return code: {result.returncode}")
            return False
    except Exception as e:
        print(f"✗ Error running init script: {e}")
        return False

def step_4_verify():
    """Step 4: Verify the knowledge graph is populated."""
    print_header("STEP 4: Verifying Knowledge Graph")

    try:
        driver = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "rasacare"))
        with driver.session() as session:
            # Count nodes
            result = session.run("MATCH (n) RETURN COUNT(n) AS count")
            node_count = result.single()["count"]

            # Count relationships
            result = session.run("MATCH ()-[r]->() RETURN COUNT(r) AS count")
            rel_count = result.single()["count"]

            driver.close()

            print(f"✓ Knowledge Graph populated:")
            print(f"  - Total nodes: {node_count}")
            print(f"  - Total relationships: {rel_count}")

            if node_count > 0 and rel_count > 0:
                return True
    except Exception as e:
        print(f"✗ Verification failed: {e}")

    return False

def step_5_next_steps():
    """Step 5: Show next steps."""
    print_header("STEP 5: Next Steps")

    print("✓ Knowledge Graph is ready!")
    print("\nYou can now:")
    print("  1. Re-run the diet model evaluation:")
    print("     python backend/evaluate_diet_model.py")
    print("\n  2. View Neo4j Browser:")
    print("     http://localhost:7474")
    print("     Username: neo4j")
    print("     Password: rasacare")
    print("\n  3. Test the API:")
    print("     curl http://localhost:8000/api/v1/kg/stats")

def main():
    """Run the setup process."""
    print("\n")
    print("╔" + "=" * 78 + "╗")
    print("║" + " " * 78 + "║")
    print("║" + "  RasaCare Knowledge Graph Setup".center(78) + "║")
    print("║" + "  Enable Ayurvedic Knowledge Integration".center(78) + "║")
    print("║" + " " * 78 + "║")
    print("╚" + "=" * 78 + "╝")

    # Run setup steps
    steps = [
        ("Neo4j Desktop Installation", step_1_check_installed),
        ("Neo4j Running Status", step_2_check_running),
        ("Initialize Knowledge Graph", step_3_initialize_kg),
        ("Verify Setup", step_4_verify),
    ]

    for step_name, step_func in steps:
        try:
            if not step_func():
                print(f"\n✗ Setup stopped at: {step_name}")
                print("\nTo troubleshoot, see NEO4J_SETUP.md for detailed instructions.")
                return False
        except Exception as e:
            print(f"\n✗ Error in {step_name}: {e}")
            return False

    # Show next steps
    step_5_next_steps()
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
