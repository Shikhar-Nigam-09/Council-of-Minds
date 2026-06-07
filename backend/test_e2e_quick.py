import urllib.request
import time
import json

data = json.dumps({'email': 'test_e2e_5@example.com', 'display_name': 'Test E2E 5', 'password': 'SecurePassword123!'}).encode()
req = urllib.request.Request('http://127.0.0.1:8000/api/v1/auth/register', data=data, headers={'Content-Type': 'application/json'}, method='POST')
try:
    with urllib.request.urlopen(req) as res:
        print('Registration response:', res.status, res.read().decode())
except urllib.error.HTTPError as e:
    print('Registration failed HTTPError:', e.code, e.read().decode())
except Exception as e:
    print('Registration failed Exception:', e)
