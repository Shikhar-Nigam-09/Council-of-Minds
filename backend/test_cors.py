import urllib.request
req = urllib.request.Request('http://127.0.0.1:8000/api/v1/auth/token', method='OPTIONS', headers={'Origin': 'http://localhost:5173', 'Access-Control-Request-Method': 'POST'})
try:
    with urllib.request.urlopen(req) as res:
        print(res.status)
        print(res.headers)
except Exception as e:
    print(e)
