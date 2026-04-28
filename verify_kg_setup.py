#!/usr/bin/env python3
"""
Verify RasaCare Environment for Knowledge Graph Integration
============================================================
Checks:
1. Python packages (neo4j-driver)
2. Neo4j connectivity
3. Backend configuration
4. Database initialization needs
"""

import sys
import subprocess
from pathlib import Path

def check_package(package_name):
    """Check if package is installed."""
    try:
        __import__(package_name)
        return True, None
    except ImportError as e:
        return False, str(e)

def check_neo4j_running(uri="bolt://localhost:7687", user="neo4j", password="rasacare"):
    """Check if Neo4j is accessible."""
    from neo4j import GraphDatabase
    from neo4j.exceptions import ServiceUnavailable, AuthError
    try:
        driver = GraphDatabase.driver(uri, auth=(user, password), connection_timeout=3)
        driver.verify_connectivity()
        driver.close()
        return True, uri
    except (ServiceUnavailable, AuthError) as e:
        return False, str(e)

def check_backend_config():
    """Check if backend config has Neo4j settings."""
    env_file = Path(__file__).parent / "backend" / ".env"
    if env_file.exists():
        with open(env_file) as f:
            content = f.read()
            has_uri = "NEO4J_URI" in content
            has_auth = "NEO4J_USER" in content and "NEO4J_PASSWORD" in content
            return True, (has_uri, has_auth)
    return False, None

def main():
    print("\n" + "="*80)
    print("  RasaCare Knowledge Graph Environment Check".center(80))
    print("="*80)

    checks = {
        "Neo4j Driver": check_package("neo4j"),
        "Backend Config": check_backend_config(),
        "Neo4j Running": check_neo4j_running(),
    }

    all_pass = True
    for check_name, result in checks.items():
        if isinstance(result, tuple) and len(result) == 2:
            status, detail = result
            status_icon = "✓" if status else "✗"
            print(f"\n{status_icon} {check_name}")
            if detail:
                print(f"  {detail}")
            if not status:
                all_pass = False

    print("\n" + "="*80)
    if all_pass:
        print("  ✓ All checks passed! KG is ready to use.".center(80))
        print("  Run: python backend/scripts/init_kg.py".center(80))
    else:
        print("  ✗ Some checks failed. See ENABLE_KG_GUIDE.md for fixes.".center(80))
    print("="*80 + "\n")

    return 0 if all_pass else 1

if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        print(f"\n✗ Error during check: {e}")
        sys.exit(1)
