"""Poll the live backend scanner/feature state to diagnose why scanned_count stays 0.

This is a file-based debug client (no inline python). It polls scanner status/runtime
a few times over ~20s to see whether FEATURE_VECTOR_UPDATED_EVENT ever reaches layer5.
"""
import json
import time
import urllib.request

BASE = "http://127.0.0.1:8000"


def get(path):
    try:
        with urllib.request.urlopen(urllib.request.Request(BASE + path, headers={"User-Agent": "diag"}), timeout=6) as r:
            return json.loads(r.read().decode())
    except Exception as exc:
        return {"error": str(exc)}


def main():
    print("=== Scanner Status (polled) ===")
    for i in range(4):
        st = get("/api/v1/scanner/status")
        rt = get("/api/v1/scanner/runtime")
        print(f"[poll {i}] scanned_count={st.get('scanned_count')} candidates={len(st.get('candidates') or [])} runtime={rt.get('runtime')}")
        time.sleep(5)

    print("\n=== Sample runtime ===")
    print(json.dumps(get("/api/v1/scanner/runtime"), indent=1))


if __name__ == "__main__":
    main()
