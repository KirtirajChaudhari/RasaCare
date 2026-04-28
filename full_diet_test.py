"""Full diet API test — writes result to diet_test_result.json"""
import requests, json, sys, time

BASE = "http://127.0.0.1:8000/api/v1"
PATIENT_ID = "cdf48395-6fe8-4122-927f-da9e74926fb6"

# Login
r = requests.post(f"{BASE}/auth/login/access-token",
                  data={"username": "doctor_test@rasacare.com", "password": "testpass"})
assert r.status_code == 200, f"Login failed: {r.status_code} {r.text}"
token = r.json()["access_token"]
h = {"Authorization": f"Bearer {token}"}
print("Logged in OK")

# Generate
print("Calling generate...")
t0 = time.time()
r = requests.post(f"{BASE}/diet/generate/{PATIENT_ID}", headers=h, timeout=120)
elapsed = time.time() - t0
print(f"Status: {r.status_code}  ({elapsed:.1f}s)")

if r.status_code != 200:
    print(f"Error: {r.text[:2000]}")
    sys.exit(1)

plan = r.json()

# Write full response
with open("diet_test_result.json", "w") as f:
    json.dump(plan, f, indent=2, default=str)
print(f"Full response saved to diet_test_result.json ({len(json.dumps(plan))} bytes)")

# Quick summary
print(f"\nPatient: {plan.get('patient_name')}")
print(f"Prakriti: {plan.get('prakriti')}")
print(f"Dominant doshas: {plan.get('dominant_doshas')}")
print(f"Confidence: {plan.get('confidence')} ({plan.get('confidence_level')})")

meals = plan.get("meals", {})
for meal_key in ["breakfast", "lunch", "dinner"]:
    meal = meals.get(meal_key, {})
    items = meal.get("items", [])
    calories = meal.get("total_calories_effective", "?")
    expl = meal.get("explanation", "")[:80]
    print(f"\n{meal_key.upper()} ({calories} kcal, {len(items)} items):")
    for it in meal.get("item_scores", []):
        print(f"  {it.get('name'):20s} | {it.get('category_group'):8s} | {it.get('serving_grams'):4d}g | score={it.get('total_score', 0):.3f} | {it.get('dosha_rule_effect', '?'):10s} | pathya={it.get('pathya_class', '-')}")

print(f"\nNutritional summary keys: {list(plan.get('nutritional_summary', {}).keys())}")
print(f"Ayurvedic analysis keys: {list(plan.get('ayurvedic_analysis', {}).keys())}")
print(f"Viruddha warnings: {plan.get('viruddha_warnings', [])}")
print(f"KG warnings: {plan.get('kg_warnings', [])}")
print(f"Structured warnings count: {len(plan.get('structured_warnings', []))}")
for w in plan.get("structured_warnings", [])[:5]:
    print(f"  [{w.get('severity')}] {w.get('message', '')[:80]}")

print(f"\nDiet plan ID: {plan.get('diet_plan_id')}")
print(f"Version ID: {plan.get('version_id')}")
print("\nDONE")
