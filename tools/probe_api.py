import urllib.request

urls = [
    'http://127.0.0.1:8000/health',
    'http://127.0.0.1:8000/api/v1/system/health',
    'http://127.0.0.1:8000/api/v1/market/feed-health',
    'http://127.0.0.1:8000/api/v1/websocket/health',
    'http://127.0.0.1:8000/api/v1/market/regime',
]
for u in urls:
    print('URL:', u)
    try:
        with urllib.request.urlopen(u, timeout=10) as r:
            body = r.read().decode('utf-8')
            print('STATUS', r.status)
            print(body)
    except Exception as exc:
        print('ERROR', type(exc).__name__, exc)
    print('---')
