"""Quick diet API test"""
import requests, json, sys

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
r = requests.post(f"{BASE}/diet/generate/{PATIENT_ID}", headers=h, timeout=120)
print(f"Status: {r.status_code}")
if r.status_code == 200:
    plan = r.json()
    print(json.dumps(plan, indent=2, default=str)[:3000])
else:
    print(f"Error: {r.text[:2000]}")
