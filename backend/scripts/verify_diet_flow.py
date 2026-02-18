import requests
import sys
import os

# Configuration
API_URL = "http://localhost:8000/api/v1"
DOCTOR_EMAIL = "doctor_test@rasacare.com" # Ensure this user exists or is created
DOCTOR_PASSWORD = "testpass"

def login():
    print(f"Logging in as {DOCTOR_EMAIL}...")
    try:
        print("Sending login request...")
        response = requests.post(f"{API_URL}/auth/login/access-token", data={
            "username": DOCTOR_EMAIL,
            "password": DOCTOR_PASSWORD
        }, timeout=10)
        print(f"Login response status: {response.status_code}")
        response.raise_for_status()
        token = response.json()["access_token"]
        print("Login successful, token received.")
        return token
    except Exception as e:
        print(f"Login failed: {e}")
        if hasattr(e, 'response') and e.response is not None:
             print(e.response.text)
        return None

def main():
    token = login()
    if not token:
        print("Cannot proceed without token.")
        sys.exit(1)
        
    headers = {"Authorization": f"Bearer {token}"}
    
    # 1. Get a patient (or just pick the first one)
    print("Fetching patients...")
    try:
        resp = requests.get(f"{API_URL}/patients", headers=headers)
        resp.raise_for_status()
        patients = resp.json()
        if not patients:
            print("No patients found. Please create a patient first.")
            sys.exit(1)
        
        patient = patients[0]
        patient_id = patient["id"]
        print(f"Selected Patient: {patient['name']} (ID: {patient_id})")
        
    except Exception as e:
         print(f"Failed to fetch patients: {e}")
         sys.exit(1)

    # 2. Generate Diet Plan
    print(f"Generating diet plan for patient {patient_id}...")
    diet_plan = None
    try:
        resp = requests.post(f"{API_URL}/diet/generate/{patient_id}", headers=headers)
        resp.raise_for_status()
        diet_plan = resp.json()
        print("Diet Plan Generated Successfully!")
        # print(diet_plan) # Debug if needed
    except Exception as e:
        print(f"Diet generation failed: {e}")
        if hasattr(e, 'response') and e.response is not None:
             print(e.response.text)
        sys.exit(1)
        
    # 3. Generate PDF
    print("Generating PDF...")
    try:
        # The backend expects the raw diet plan object
        resp = requests.post(f"{API_URL}/diet/utils/generate-pdf", json=diet_plan, headers=headers)
        resp.raise_for_status()
        result = resp.json()
        print(f"PDF Generated! URL: {result.get('url')}")
    except Exception as e:
        print(f"PDF generation failed: {e}")
        if hasattr(e, 'response') and e.response is not None:
             print(e.response.text)

if __name__ == "__main__":
    main()
