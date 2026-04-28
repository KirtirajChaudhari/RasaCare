"""
run_csv_builder.py — wrapper to run build_condition_csv.py with file-based logging
"""
import sys
import traceback

LOG = "csv_builder_log.txt"
log_file = open(LOG, "w", encoding="utf-8")
sys.stdout = log_file
sys.stderr = log_file

try:
    import build_condition_csv
    build_condition_csv.main()
except Exception:
    traceback.print_exc()
finally:
    log_file.flush()
    log_file.close()
