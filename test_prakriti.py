import requests, json

# Login
r = requests.post('http://127.0.0.1:8000/api/v1/auth/login/access-token', data={'username':'doctor_test@rasacare.com','password':'testpass'})
token = r.json()['access_token']
headers = {'Authorization': f'Bearer {token}'}

# Test questionnaire endpoint (Vata-like answers = option 1 for most)
answers = {f'q{i}': 1 for i in range(1, 21)}
r = requests.post('http://127.0.0.1:8000/api/v1/ml/prakriti-predict-questionnaire', json=answers, headers=headers)
print(f'Status: {r.status_code}')
print(json.dumps(r.json(), indent=2))
