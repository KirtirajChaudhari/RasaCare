import requests
import json
import sys

API_URL = "http://127.0.0.1:8000/api/v1"
DOCTOR_EMAIL = "doctor_test@rasacare.com"
DOCTOR_PASSWORD = "testpass"

def run():
    print(f"1. Login as {DOCTOR_EMAIL}...")
    try:
        resp = requests.post(f"{API_URL}/auth/login/access-token", data={
            "username": DOCTOR_EMAIL,
            "password": DOCTOR_PASSWORD
        })
        resp.raise_for_status()
        token = resp.json()["access_token"]
        print("   -> Login Success")
    except Exception as e:
        print(f"   -> Login Failed: {e}")
        return

    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    print("2. GET Profile...")
    resp = requests.get(f"{API_URL}/doctor/profile", headers=headers)
    print(f"   -> Status: {resp.status_code}")
    if resp.status_code == 200:
        print(f"   -> Data: {resp.json()}")
    
    print("3. UPDATE Profile...")
    payload = {
        "name": "Dr. Simulation", 
        "gender": "Male", 
        "contact_details": "Simulation Contact"
    }
    try:
        resp = requests.put(f"{API_URL}/doctor/profile", json=payload, headers=headers)
        print(f"   -> Status: {resp.status_code}")
        print(f"   -> Response: {resp.text}")
    except Exception as e:
        print(f"   -> Request Failed: {e}")

if __name__ == "__main__":
    run()
