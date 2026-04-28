"""
run_scraper.py — wrapper that logs all output to scraper_log.txt
to work around PowerShell encoding issues.
"""
import sys
import io
import traceback

LOG = "scraper_log.txt"

# Redirect stdout/stderr to file
log_file = open(LOG, "w", encoding="utf-8")
sys.stdout = log_file
sys.stderr = log_file

try:
    # Step 0: Environment check
    print("=== ENVIRONMENT CHECK ===")
    print(f"Python: {sys.executable}")
    print(f"Version: {sys.version}")
    
    print("\nChecking imports...")
    try:
        import requests
        print(f"  requests: {requests.__version__}")
    except ImportError as e:
        print(f"  requests: MISSING - {e}")
    
    try:
        import bs4
        print(f"  bs4: {bs4.__version__}")
    except ImportError as e:
        print(f"  bs4: MISSING - {e}")
        print("  Installing beautifulsoup4...")
        import subprocess
        subprocess.check_call([sys.executable, "-m", "pip", "install", "beautifulsoup4", "lxml"])
        import bs4
        print(f"  bs4: {bs4.__version__} (just installed)")
    
    try:
        import lxml
        print(f"  lxml: OK")
    except ImportError as e:
        print(f"  lxml: MISSING - {e}")
        print("  Installing lxml...")
        import subprocess
        subprocess.check_call([sys.executable, "-m", "pip", "install", "lxml"])
        import lxml
        print(f"  lxml: OK (just installed)")
    
    print("\n=== RUNNING SCRAPER ===\n")
    
    # Run the actual scraper
    import scrape_caraka
    scrape_caraka.main()
    
    print("\n=== SCRAPER COMPLETE ===")
    
except Exception:
    traceback.print_exc()
finally:
    log_file.flush()
    log_file.close()
