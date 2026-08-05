"""Verify the live /api/v1/debug/production-validation endpoint response shape.

Phase 1.5 verification — read-only. Does not modify any production code.
"""

import json
import urllib.request

URL = "http://127.0.0.1:8000/debug/production-validation"


def main() -> int:
    print("=" * 70)
    print("  Phase 1.5 LIVE Endpoint Verification")
    print("=" * 70)
    try:
        req = urllib.request.Request(URL, headers={"User-Agent": "phase1_5-verifier"})
        with urllib.request.urlopen(req, timeout=120) as resp:
            raw = resp.read().decode("utf-8")
            data = json.loads(raw)
    except Exception as exc:  # noqa: BLE001
        print("ERROR: could not reach endpoint:", exc)
        return 1

    print("HTTP OK")
    print("mode:", data.get("mode"))
    print("readiness_score:", data.get("readiness_score"))
    print("readiness_verdict:", data.get("readiness_verdict"))
    print()

    inf = data.get("infrastructure", {})
    print("infrastructure keys:", list(inf.keys()))
    for k, v in inf.items():
        print("  ", k, "->", v)
    print()

    ebl = data.get("event_bus_live", {})
    print("event_bus_live keys:", list(ebl.keys()))
    print("  registered_events count:", len(ebl.get("registered_events", []) or []))
    print("  subscriber_count:", ebl.get("subscriber_count"))
    print("  callback_count:", ebl.get("callback_count"))
    print("  processed_events:", ebl.get("processed_events"))
    print("  dropped_events:", ebl.get("dropped_events"))
    print("  last_published_event:", ebl.get("last_published_event"))
    print("  last_published_timestamp:", ebl.get("last_published_timestamp"))
    print("  health:", json.dumps(ebl.get("health", {})))
    print()

    print("reports_generated:")
    print(json.dumps(data.get("reports_generated", {}), indent=2))
    print()

    summary = data.get("summary", {})
    print("summary keys:", list(summary.keys()))
    print("  runtime:", summary.get("runtime"))
    print("  eventbus:", summary.get("eventbus"))
    print("  api:", summary.get("api"))
    print("  ownership:", summary.get("ownership"))
    print("  trace:", summary.get("trace"))
    print()

    print("result counts:")
    print("  runtime_results:", len(data.get("runtime_results", [])))
    print("  eventbus_results:", len(data.get("eventbus_results", [])))
    print("  api_results:", len(data.get("api_results", [])))
    print("  ownership_results:", len(data.get("ownership_results", [])))
    print("  trace_results:", len(data.get("trace_results", [])))
    print()

    # Sample first api result to show http_status / latency captured
    api_results = data.get("api_results", [])
    if api_results:
        print("sample api result[0]:")
        print(json.dumps(api_results[0], indent=2))

    # Check for any FAIL/MISSING in runtime results
    runtime_results = data.get("runtime_results", [])
    fail_count = sum(1 for r in runtime_results if r.get("status") == "FAIL")
    missing_count = sum(1 for r in runtime_results if r.get("status") == "MISSING")
    pass_count = sum(1 for r in runtime_results if r.get("status") == "PASS")
    print()
    print(f"runtime status breakdown -> PASS: {pass_count}, FAIL: {fail_count}, MISSING: {missing_count}")

    print()
    print("=" * 70)
    print("  VERIFICATION COMPLETE")
    print("=" * 70)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

