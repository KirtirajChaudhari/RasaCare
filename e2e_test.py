"""End-to-end integration test for the clinical upgrade."""
import requests
import json
import sys
from datetime import date, timedelta

BASE = "http://127.0.0.1:8001/api/v1"
RESULTS = []
LOG_LINES = []

def log(msg):
    print(msg)
    LOG_LINES.append(msg)

def pass_test(msg):
    print(f"  PASS: {msg}")
    LOG_LINES.append(f"  PASS: {msg}")
    RESULTS.append(("PASS", msg))

def fail_test(msg):
    print(f"  FAIL: {msg}")
    LOG_LINES.append(f"  FAIL: {msg}")
    RESULTS.append(("FAIL", msg))

# ─── TEST 1: Health ───
log("\n=== TEST 1: Health Check ===")
r = requests.get(f"{BASE}/health", timeout=10)
log(f"  Status: {r.status_code}  Body: {r.json()}")

# ─── TEST 2: Login ───
log("\n=== TEST 2: Login ===")
r = requests.post(f"{BASE}/auth/login/access-token",
                   data={"username": "doctor_test@rasacare.com", "password": "testpass"},
                   timeout=10)
assert r.status_code == 200, f"Login failed: {r.status_code} {r.text}"
token_data = r.json()
TOKEN = token_data["access_token"]
HEADERS = {"Authorization": f"Bearer {TOKEN}"}
log(f"  Status: {r.status_code}  Role: {token_data.get('role')}  Token: {TOKEN[:20]}...")

# ─── TEST 3: Get patients ───
log("\n=== TEST 3: Get Patients ===")
r = requests.get(f"{BASE}/patients", headers=HEADERS, timeout=10)
log(f"  Status: {r.status_code}")
patients = r.json()
if not isinstance(patients, list):
    patients = [patients]
log(f"  Count: {len(patients)}")
# Find one with prakriti
test_patient = None
for p in patients:
    if p.get("prakriti"):
        test_patient = p
        break
if not test_patient and patients:
    test_patient = patients[0]
pid = test_patient["id"]
log(f"  Using: {test_patient['name']} (ID: {pid}, Prakriti: {test_patient.get('prakriti')})")

# ─── TEST 4: Add CKD Stage 3 medical history ───
log("\n=== TEST 4: Add Medical History (CKD_3) ===")
med_body = {
    "condition_code": "CKD_3",
    "condition_name": "CKD Stage 3",
    "severity": "moderate",
    "egfr": 42.0,
    "creatinine": 1.7,
    "diagnosed_on": "2024-01-15",
    "notes": "Monitoring every 3 months",
    "is_active": True
}
r = requests.post(f"{BASE}/patients/{pid}/medical-histories",
                   headers=HEADERS, json=med_body, timeout=10)
log(f"  Status: {r.status_code}")
if r.status_code in (200, 201):
    med_result = r.json()
    med_id = med_result["id"]
    log(f"  Created ID: {med_id}")
    log(f"  Condition: {med_result['condition_code']} / {med_result.get('condition_name')}")
    log(f"  eGFR: {med_result.get('egfr')}, Creatinine: {med_result.get('creatinine')}")
else:
    log(f"  ERROR: {r.text}")
    med_id = None

# ─── TEST 5: Add cholecystectomy surgical history ───
log("\n=== TEST 5: Add Surgical History (CHOLECYSTECTOMY) ===")
surg_date = (date.today() - timedelta(days=60)).isoformat()
surg_body = {
    "surgery_code": "CHOLECYSTECTOMY",
    "surgery_name": "Gallbladder Removal",
    "surgery_type": "major_abdominal",
    "surgery_date": surg_date,
    "months_post_op": 2,
    "current_status": "recovering",
    "notes": "Laparoscopic, uncomplicated",
    "is_active": True
}
r = requests.post(f"{BASE}/patients/{pid}/surgical-histories",
                   headers=HEADERS, json=surg_body, timeout=10)
log(f"  Status: {r.status_code}")
if r.status_code in (200, 201):
    surg_result = r.json()
    surg_id = surg_result["id"]
    log(f"  Created ID: {surg_id}")
    log(f"  Surgery: {surg_result['surgery_code']} / {surg_result.get('surgery_name')}")
    log(f"  Status: {surg_result.get('current_status')}, Months: {surg_result.get('months_post_op')}")
else:
    log(f"  ERROR: {r.text}")
    surg_id = None

# ─── TEST 6: GET medical histories ───
log("\n=== TEST 6: GET Medical Histories ===")
r = requests.get(f"{BASE}/patients/{pid}/medical-histories", headers=HEADERS, timeout=10)
log(f"  Status: {r.status_code}")
med_list = r.json()
if not isinstance(med_list, list): med_list = [med_list]
log(f"  Count: {len(med_list)}")
for m in med_list:
    log(f"  - {m['condition_code']}: severity={m.get('severity')}, active={m.get('is_active')}")

# ─── TEST 7: GET surgical histories ───
log("\n=== TEST 7: GET Surgical Histories ===")
r = requests.get(f"{BASE}/patients/{pid}/surgical-histories", headers=HEADERS, timeout=10)
log(f"  Status: {r.status_code}")
surg_list = r.json()
if not isinstance(surg_list, list): surg_list = [surg_list]
log(f"  Count: {len(surg_list)}")
for s in surg_list:
    log(f"  - {s['surgery_code']}: status={s.get('current_status')}, months={s.get('months_post_op')}")

# ─── TEST 8: Generate diet plan (THE BIG ONE) ───
log("\n=== TEST 8: Generate Diet Plan ===")
r = requests.post(f"{BASE}/diet/generate/{pid}", headers=HEADERS, timeout=120)
log(f"  Status: {r.status_code}")
if r.status_code == 200:
    diet = r.json()
    log(f"  Patient: {diet.get('patient_name')}, Prakriti: {diet.get('prakriti')}")
    
    cp = diet.get("clinical_profile")
    log(f"  Clinical profile present: {cp is not None}")
    
    if cp:
        log(f"  Active conditions: {cp.get('active_conditions', [])}")
        log(f"  Active surgeries: {cp.get('active_surgeries', [])}")
        log(f"  Meal pattern: {cp.get('meal_pattern')}")
        log(f"  Calorie factor: {cp.get('calorie_factor')}")
        log(f"  Protein floor: {cp.get('protein_floor_g')}g")
        log(f"  Excluded foods: {cp.get('excluded_food_count')}")
        
        caps = cp.get("nutrient_caps", {})
        if caps:
            log(f"  Nutrient caps: {json.dumps(caps, indent=2)}")
        
        warnings = cp.get("clinical_warnings", [])
        log(f"  Clinical warnings: {len(warnings)}")
        for w in warnings:
            if isinstance(w, dict):
                log(f"    - [{w.get('severity')}] {w.get('message')}")
            else:
                log(f"    - {w}")
    
    # Meals summary
    meals = diet.get("meals", {})
    for mk in ("breakfast", "lunch", "dinner"):
        meal = meals.get(mk, {})
        items = meal.get("items", [])
        log(f"  {mk}: {', '.join(items[:5])}")
    
    # Save full result
    with open("e2e_diet_result.json", "w") as f:
        json.dump(diet, f, indent=2, default=str)
    log("  Full result saved to e2e_diet_result.json")
else:
    log(f"  ERROR: {r.text[:500]}")
    cp = None

# ─── ASSERTIONS ───
log("\n=== ASSERTIONS ===")

# A1: CKD_3 in active conditions
if cp and "CKD_3" in (cp.get("active_conditions") or []):
    pass_test("CKD_3 in active conditions")
else:
    conditions = cp.get("active_conditions", []) if cp else []
    fail_test(f"CKD_3 not in active conditions (got: {conditions})")

# A2: Protein cap (CKD = low protein)
prot = (cp.get("nutrient_caps") or {}).get("protein_g") if cp else None
if prot and prot <= 60:
    pass_test(f"Protein cap set ({prot}g)")
else:
    fail_test(f"Protein cap missing or too high (got: {prot})")

# A3: CHOLECYSTECTOMY in active surgeries
if cp and "CHOLECYSTECTOMY" in (cp.get("active_surgeries") or []):
    pass_test("CHOLECYSTECTOMY in active surgeries")
else:
    surgeries = cp.get("active_surgeries", []) if cp else []
    fail_test(f"CHOLECYSTECTOMY not in active surgeries (got: {surgeries})")

# A4: Fat cap (cholecystectomy = low fat)
fat = (cp.get("nutrient_caps") or {}).get("fat_g") if cp else None
if fat and fat <= 40:
    pass_test(f"Fat cap set ({fat}g) - cholecystectomy active")
else:
    fail_test(f"Fat cap missing or too high (got: {fat})")

# A5: Clinical warnings present
warnings_count = len(cp.get("clinical_warnings", [])) if cp else 0
if warnings_count > 0:
    pass_test(f"{warnings_count} clinical warnings present")
else:
    fail_test("No clinical warnings in response")

# ─── TEST 9: Update medical history ───
log("\n=== TEST 9: Update Medical History ===")
if med_id:
    update_body = {"egfr": 51.0, "severity": "controlled"}
    r = requests.put(f"{BASE}/patients/{pid}/medical-histories/{med_id}",
                      headers=HEADERS, json=update_body, timeout=10)
    log(f"  Status: {r.status_code}")
    if r.status_code == 200:
        updated = r.json()
        log(f"  eGFR now: {updated.get('egfr')}, severity: {updated.get('severity')}")
    else:
        log(f"  ERROR: {r.text}")
else:
    log("  SKIP: no med_id")

# ─── TEST 10: Delete medical history ───
log("\n=== TEST 10: Delete Medical History ===")
if med_id:
    r = requests.delete(f"{BASE}/patients/{pid}/medical-histories/{med_id}",
                         headers=HEADERS, timeout=10)
    log(f"  Status: {r.status_code}")
else:
    log("  SKIP: no med_id")

# ─── TEST 11: Delete surgical history ───
log("\n=== TEST 11: Delete Surgical History ===")
if surg_id:
    r = requests.delete(f"{BASE}/patients/{pid}/surgical-histories/{surg_id}",
                         headers=HEADERS, timeout=10)
    log(f"  Status: {r.status_code}")
else:
    log("  SKIP: no surg_id")

# ─── Summary ───
log("\n" + "=" * 50)
log("=== FINAL RESULTS ===")
log("=" * 50)
passes = sum(1 for s, _ in RESULTS if s == "PASS")
fails = sum(1 for s, _ in RESULTS if s == "FAIL")
for status, msg in RESULTS:
    log(f"  {status}: {msg}")
log(f"\n  {passes} passed, {fails} failed out of {len(RESULTS)} assertions")
log("=" * 50)

# Write results to file for inspection
with open("e2e_test_output.txt", "w") as f:
    f.write("\n".join(LOG_LINES))
