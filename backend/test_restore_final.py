import urllib.request
import urllib.parse
import json
import time
import random

print('Waiting for server to start...')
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

email = f'test_restore_{random.randint(10000, 99999)}@gmail.com'
password = 'SecurePassword123!'

print(f'\nTesting registration for {email}...')
data = json.dumps({'email': email, 'display_name': 'Test Restore', 'password': password}).encode()
req = urllib.request.Request('http://127.0.0.1:8000/api/v1/auth/register', data=data, headers={'Content-Type': 'application/json'}, method='POST')
try:
    with urllib.request.urlopen(req) as res:
        print('Registration response:', res.status, res.read().decode())
except urllib.error.HTTPError as e:
    print('Registration failed HTTPError:', e.code, e.read().decode())
    exit(1)

print('\nTesting token login...')
token_data = urllib.parse.urlencode({'username': email, 'password': password}).encode()
req2 = urllib.request.Request('http://127.0.0.1:8000/api/v1/auth/token', data=token_data, headers={'Content-Type': 'application/x-www-form-urlencoded'}, method='POST')
token = None
try:
    with urllib.request.urlopen(req2) as res:
        body = res.read().decode()
        print('Token response:', res.status, body)
        token = json.loads(body).get('access_token')
except urllib.error.HTTPError as e:
    print('Token failed HTTPError:', e.code, e.read().decode())
    exit(1)

print('\nTesting protected endpoint (preferences)...')
req3 = urllib.request.Request('http://127.0.0.1:8000/api/v1/preferences', headers={'Authorization': f'Bearer {token}'})
try:
    with urllib.request.urlopen(req3) as res:
        print('Preferences response:', res.status, res.read().decode())
except urllib.error.HTTPError as e:
    print('Preferences failed HTTPError:', e.code, e.read().decode())
    exit(1)

print('\nTesting invalid token rejection...')
req4 = urllib.request.Request('http://127.0.0.1:8000/api/v1/preferences', headers={'Authorization': 'Bearer invalid-token'})
try:
    with urllib.request.urlopen(req4) as res:
        print('Failed: Invalid token was accepted!')
        exit(1)
except urllib.error.HTTPError as e:
    print('Invalid token rejection:', e.code, e.read().decode())
    if e.code == 401 or e.code == 403:
        print('Success! Invalid token properly rejected.')
    else:
        print('Failed: Unexpected status code for invalid token.')

