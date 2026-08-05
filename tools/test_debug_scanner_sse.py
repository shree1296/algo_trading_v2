import sys
import requests

URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000/debug/scanner/stream"

try:
    r = requests.get(URL, stream=True, timeout=10)
    print("STATUS:", r.status_code)
    print("CONTENT-TYPE:", r.headers.get("content-type"))
    print("---- first 10 lines ----")
    for i, line in enumerate(r.iter_lines()):
        if i >= 10:
            break
        if line is None:
            continue
        print(line.decode("utf-8", errors="replace") if isinstance(line, (bytes, bytearray)) else line)
except Exception as e:
    print("ERROR:", repr(e))
    raise

