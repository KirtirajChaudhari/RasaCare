import requests
BASE = "http://127.0.0.1:8001/api/v1"
tok = requests.post(f"{BASE}/auth/login/access-token",
                    data={"username":"doctor_test@rasacare.com","password":"testpass"}).json()["access_token"]
r = requests.get(f"{BASE}/patients", headers={"Authorization": f"Bearer {tok}"})
print("Status:", r.status_code)
print("Body:", repr(r.text[:2000]))
