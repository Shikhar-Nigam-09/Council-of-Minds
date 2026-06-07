import urllib.request
import urllib.parse
import json

data = urllib.parse.urlencode({'username': 'test@example.com', 'password': 'password123'}).encode()
req = urllib.request.Request('http://127.0.0.1:8000/api/v1/auth/token', data=data, headers={'Content-Type': 'application/x-www-form-urlencoded'}, method='POST')
try:
    with urllib.request.urlopen(req) as res:
        print('Token response:', res.status, res.read().decode())
except urllib.error.HTTPError as e:
    print('Token failed HTTPError:', e.code, e.read().decode())
except Exception as e:
    print('Token failed Exception:', e)
