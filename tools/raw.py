import requests

payload = requests.get(
    "http://127.0.0.1:8000/debug/livequotes/raw"
).json()

print(type(payload))
print(payload.keys())
print(type(payload["quotes"]))
print(len(payload["quotes"]))