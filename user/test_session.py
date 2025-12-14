import requests

LOGIN_URL = "http://127.0.0.1:8000/accounts/login/"
DASHBOARD_URL = "http://127.0.0.1:8000/patient_dashboard/"

payload = {
    "username": "Fatah123",
    "password": "fatah@123"
}

s = requests.Session()
r = s.post(LOGIN_URL, data=payload)

print("Cookies after login:")
print(s.cookies)

r2 = s.get(DASHBOARD_URL)
print("Status accessing dashboard:", r2.status_code)