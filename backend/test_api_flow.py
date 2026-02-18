import requests
from app.core.config import settings
import sys

# BASE_URL = "http://localhost:8000"
# Running locally via python, so need to ensure uvicorn is running or test directly via code?
# For verification, better to use TestClient or run uvicorn in background.
# Given environment constraints, let's use TestClient which doesn't require separate process.

from fastapi.testclient import TestClient
from app.main import app
from app.core.security import create_access_token

def test_endpoints():
    client = TestClient(app)


    # 1. Login to get token
    # We know the credentials from seed_diet_test.py
    login_data = {"username": "doctor_test@rasacare.com", "password": "testpass"}
    response = client.post("/api/v1/auth/login/access-token", data=login_data)
    
    if response.status_code != 200:
        print(f"Login Failed: {response.text}")
        return
        
    token = response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print("Login Successful.")

    # 2. Get Patient ID (Hardcoded logic or fetch)
    # We'll fetch patients to find the one we seeded
    resp_patients = client.get("/api/v1/patients/", headers=headers)
    if resp_patients.status_code != 200:
        print(f"Fetch Patients Failed: {resp_patients.text}")
        return
    
    patients = resp_patients.json()
    target_patient = next((p for p in patients if p["name"] == "Pitta Test Patient"), None)
    
    if not target_patient:
        print("Target Patient 'Pitta Test Patient' not found.")
        if patients:
            target_patient = patients[0]
            print(f"Fallback: Using first available patient: {target_patient['name']}")
        else:
             print("No patients found in DB. Cannot proceed.")
             return
        
    patient_id = target_patient["id"]
    print(f"Found Patient ID: {patient_id}")

    # 3. Generate Diet Plan
    print(f"Generating diet for {patient_id}...")
    resp_diet = client.post(f"/api/v1/diet/generate/{patient_id}", headers=headers)
    
    if resp_diet.status_code != 200:
         print(f"Diet Generation Failed: {resp_diet.text}")
         return

    diet_plan = resp_diet.json()
    print("Diet Plan Generated Successfully.")
    print(f"Meals Example (Breakfast): {diet_plan['meals']['breakfast']['items']}")
    print(f"Warnings: {diet_plan['viruddha_warnings']}")

    # 4. Generate PDF
    print("Generating PDF...")
    resp_pdf = client.post("/api/v1/diet/utils/generate-pdf", json=diet_plan, headers=headers)
    
    if resp_pdf.status_code != 200:
        print(f"PDF Generation Failed: {resp_pdf.text}")
        return
        
    pdf_url = resp_pdf.json()["url"]
    print(f"PDF Generated. URL: {pdf_url}")


if __name__ == "__main__":
    with open("api_test_results.txt", "w") as f:
        sys.stdout = f
        sys.stderr = f
        print("Starting test_api_flow...")
        try:
            test_endpoints()
        except Exception:
            import traceback
            traceback.print_exc()
