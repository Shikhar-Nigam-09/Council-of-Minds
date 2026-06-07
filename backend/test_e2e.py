import urllib.request
import time
import json

print('Waiting up to 60 seconds for server to start...')
for i in range(30):
    try:
        req = urllib.request.Request('http://127.0.0.1:8000/api/v1/health')
        with urllib.request.urlopen(req, timeout=2.0) as res:
            if res.status == 200:
                print('Server is up!')
                break
    except Exception:
        pass
    time.sleep(2)
else:
    print('Server did not start in time.')
    exit(1)

print('Testing registration...')
data = json.dumps({'email': 'test_e2e_3@example.com', 'display_name': 'Test E2E 3', 'password': 'SecurePassword123!'}).encode()
req = urllib.request.Request('http://127.0.0.1:8000/api/v1/auth/register', data=data, headers={'Content-Type': 'application/json'}, method='POST')
try:
    with urllib.request.urlopen(req) as res:
        print('Registration response:', res.status, res.read().decode())
except urllib.error.HTTPError as e:
    print('Registration failed:', e.code, e.read().decode())
    exit(1)

print('Testing login...')
login_data = json.dumps({'email': 'test_e2e_3@example.com', 'password': 'SecurePassword123!'}).encode()
req2 = urllib.request.Request('http://127.0.0.1:8000/api/v1/auth/login', data=login_data, headers={'Content-Type': 'application/json'}, method='POST')
try:
    with urllib.request.urlopen(req2) as res:
        print('Login response:', res.status, res.read().decode())
except urllib.error.HTTPError as e:
    print('Login failed:', e.code, e.read().decode())
    exit(1)
