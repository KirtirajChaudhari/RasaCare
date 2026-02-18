import requests
import json
import sys

API_URL = "http://127.0.0.1:8000/api/v1"
DOCTOR_EMAIL = "doctor_test@rasacare.com"
DOCTOR_PASSWORD = "testpass"

def get_token():
    try:
        response = requests.post(f"{API_URL}/auth/login/access-token", data={
            "username": DOCTOR_EMAIL,
            "password": DOCTOR_PASSWORD
        })
        response.raise_for_status()
        return response.json()["access_token"]
    except Exception as e:
        print(f"Login failed: {e}")
        sys.exit(1)

def verify_profile():
    token = get_token()
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    print("1. Testing GET Profile (Expected 404 if new)...")
    response = requests.get(f"{API_URL}/doctor/profile", headers=headers)
    if response.status_code == 404:
        print("   -> Profile not found (Expected). Creating new...")
    elif response.status_code == 200:
        print("   -> Profile already exists. Skipping creation.")
    else:
        print(f"   -> Unexpected status: {response.status_code}")
        print(response.text)

    # CREATE
    if response.status_code == 404:
        print("2. Testing CREATE Profile...")
        payload = {
            "name": "Dr. Verification Test",
            "gender": "Male",
            "contact_details": "123-456-7890"
        }
        res = requests.post(f"{API_URL}/doctor/profile", json=payload, headers=headers)
        if res.status_code == 200:
            print("   -> Profile created successfully.")
            print(json.dumps(res.json(), indent=2))
        else:
            print(f"   -> Creation failed: {res.status_code}")
            print(res.text)
            sys.exit(1)

    # UPDATE
    print("3. Testing UPDATE Profile...")
    update_payload = {
        "contact_details": "987-654-3210 (Updated)"
    }
    res = requests.put(f"{API_URL}/doctor/profile", json=update_payload, headers=headers)
    if res.status_code == 200:
        data = res.json()
        if data["contact_details"] == "987-654-3210 (Updated)":
            print("   -> Profile updated successfully.")
        else:
            print("   -> Update verification failed!")
            print(data)
    else:
        print(f"   -> Update failed: {res.status_code}")
        print(res.text)

if __name__ == "__main__":
    verify_profile()
