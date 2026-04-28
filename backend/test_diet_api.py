"""End-to-end test for the new diet engine via the live API."""
import sys

# Only skip if NOT running as main script (i.e. when collected by pytest)
if __name__ != "__main__":
    import pytest
    pytest.skip("Live API test - run as: python test_diet_api.py", allow_module_level=True)

if __name__ == "__main__":
    import requests, json, sys

    BASE = "http://127.0.0.1:8000/api/v1"

    # 1 — Login
    print("=== LOGIN ===")
    r = requests.post(f"{BASE}/auth/login/access-token",
                      data={"username": "doctor_test@rasacare.com",
                            "password": "testpass"})
    print(f"Status: {r.status_code}")
    if r.status_code != 200:
        print("Body:", r.text[:500])
        sys.exit(1)

    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print("Token obtained ✓")

    # 2 — List patients to find one with prakriti set
    print("\n=== PATIENTS ===")
    r = requests.get(f"{BASE}/patients/", headers=headers)
    print(f"Status: {r.status_code}")
    if r.status_code != 200:
        print("Body:", r.text[:500])
        sys.exit(1)

    patients = r.json()
    if isinstance(patients, dict) and "items" in patients:
        patients = patients["items"]

    # Find a patient with prakriti
    target = None
    for p in patients:
        pid = p.get("id") or p.get("patient_id")
        prak = p.get("prakriti") or p.get("dosha_prakriti")
        name = p.get("name") or p.get("full_name", "")
        print(f"  Patient: {name!r}  id={pid}  prakriti={prak}")
        if prak and not target:
            target = p

    if not target:
        print("ERROR: No patient with prakriti found. Run seed_diet_test.py first.")
        sys.exit(1)

    patient_id = target.get("id") or target.get("patient_id")
    print(f"\nUsing patient: {target.get('name') or target.get('full_name')} (id={patient_id})")

    # 3 — Generate diet plan
    print("\n=== GENERATE DIET PLAN ===")
    r = requests.post(f"{BASE}/diet/generate/{patient_id}", headers=headers)
    print(f"Status: {r.status_code}")

    if r.status_code != 200:
        print("Error body:", r.text[:2000])
        sys.exit(1)

    plan = r.json()
    print(json.dumps(plan, indent=2, default=str)[:3000])

    # Summarise key fields
    print("\n=== SUMMARY ===")
    for key in ["patient_name", "prakriti", "confidence", "confidence_level"]:
        if key in plan:
            print(f"  {key}: {plan[key]}")

    for meal_key in ["breakfast", "lunch", "dinner"]:
        meal = plan.get(meal_key, {})
        items = meal.get("items", [])
        print(f"  {meal_key}: {len(items)} items")
        for it in items[:3]:
            print(f"    - {it.get('food_name', '?')} ({it.get('serving_grams', '?')}g)")

    warnings = plan.get("structured_warnings", [])
    print(f"  structured_warnings: {len(warnings)}")
    for w in warnings[:5]:
        print(f"    [{w.get('severity', '?')}] {w.get('message', '?')[:80]}")

    print("\n=== DONE ===")
