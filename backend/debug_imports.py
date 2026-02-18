import sys
import traceback

def test_imports():
    print("Testing WeasyPrint...")
    try:
        from weasyprint import HTML
        print("WeasyPrint HTML OK")
    except Exception:
        traceback.print_exc()

    print("\nTesting Supabase...")
    try:
        from supabase import create_client
        print("Supabase OK")
    except Exception:
        traceback.print_exc()

if __name__ == "__main__":
    with open("import_error.log", "w") as f:
        sys.stdout = f
        sys.stderr = f
        test_imports()
