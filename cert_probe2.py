"""Certification probe 2 - inspect debug/runtime pipeline state."""
import json
import urllib.request

BASE = "http://127.0.0.1:8000"


def get(path):
    try:
        req = urllib.request.Request(BASE + path, headers={"User-Agent": "cert"})
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read().decode())
    except Exception as e:
        return None, {"error": str(e)}


def main():
    paths = [
        "/api/v1/scanner/current-decision",
        "/api/v1/scanner/candidates",
        "/api/v1/option-chain/NIFTY",
        "/api/v1/signal/current",
        "/debug/pipeline",
        "/debug/runtime",
        "/debug/dashboard",
        "/debug/eventbus",
        "/debug/database",
        "/api/v1/monitoring/websocket",
        "/api/v1/monitoring/broker",
        "/api/v1/monitoring/event-bus",
    ]
    for p in paths:
        st, data = get(p)
        print("=" * 70)
        print(f"PATH: {p} -> HTTP {st}")
        if isinstance(data, dict):
            def summarize(d, depth=0):
                out = {}
                for k, v in d.items():
                    if isinstance(v, dict):
                        out[k] = summarize(v, depth + 1)
                    elif isinstance(v, list):
                        out[k] = f"<list len={len(v)}>"
                    else:
                        out[k] = v
                return out
            print(json.dumps(summarize(data), indent=1, default=str)[:2500])
        else:
            print(str(data)[:800])


if __name__ == "__main__":
    main()
