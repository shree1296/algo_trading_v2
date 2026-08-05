"""Diagnose root cause of empty Trading Cockpit - full pipeline trace.

Queries live backend endpoints to determine:
1. Whether ScannerManager is subscribed to FEATURE_VECTOR_UPDATED_EVENT
2. The actual feature_state of published vectors
3. Whether events are arriving but being skipped at the warm-up guard
4. Current decision state
5. Scanner candidates count
"""
import json
import urllib.request

BASE = "http://127.0.0.1:8000"


def get(path):
    try:
        with urllib.request.urlopen(
            urllib.request.Request(BASE + path, headers={"User-Agent": "diag"}), timeout=8
        ) as r:
            return json.loads(r.read().decode())
    except Exception as exc:
        return {"error": str(exc)}


def main():
    print("=" * 70)
    print("PIPELINE ROOT CAUSE DIAGNOSTIC")
    print("=" * 70)

    # 1. Event bus subscriber counts
    print("\n--- EVENT BUS ---")
    bus = get("/debug/eventbus")
    subs = bus.get("subscriber_counts", {})
    print("FEATURE_VECTOR_UPDATED_EVENT subs:", subs.get("FEATURE_VECTOR_UPDATED_EVENT"))
    print("SCANNER_CANDIDATE_EVENT subs:", subs.get("SCANNER_CANDIDATE_EVENT"))
    print("PROBABILITY_UPDATED_EVENT subs:", subs.get("PROBABILITY_UPDATED_EVENT"))
    print("Event bus id:", bus.get("event_bus_id"))
    print("Last published:", bus.get("health", {}).get("last_published_event"))
    print("Handled events:", bus.get("health", {}).get("handled_events"))
    print("Dropped events:", bus.get("health", {}).get("dropped_events"))

    # 2. Scanner debug
    print("\n--- SCANNER DEBUG ---")
    sc = get("/debug/scanner")
    l5 = sc.get("layer5", {})
    l4 = sc.get("layer4", {})
    print("Layer5 events_received:", l5.get("events_received"))
    print("Layer5 subscriber_event_bus_id:", l5.get("subscriber_event_bus_id"))
    print("Layer4 publisher_event_bus_id:", l4.get("publisher_event_bus_id"))
    print("Layer4 events_published:", l4.get("events_published"))
    print("Layer4 publish_success:", l4.get("publish_success"))
    print("Layer4 publish_attempted:", l4.get("publish_attempted"))
    print("Layer4 last_symbol:", l4.get("last_symbol"))
    print("Layer4 last_timestamp:", l4.get("last_timestamp"))
    print("Layer4 last_error:", l4.get("last_error"))
    print("Layer4 last_exception:", l4.get("last_exception_type"), l4.get("last_exception_message"))
    print("Layer4 events_handled:", l4.get("events_handled"))
    print("Layer4 feature_state history:", l4.get("feature_engine_initialized"))

    # 3. Scanner runtime
    print("\n--- SCANNER RUNTIME ---")
    rt = get("/api/v1/scanner/runtime")
    print(json.dumps(rt, indent=1))

    # 4. Scanner status
    print("\n--- SCANNER STATUS ---")
    st = get("/api/v1/scanner/status")
    print("running:", st.get("running"))
    print("status:", st.get("status"))
    print("scanned_count:", st.get("scanned_count"))
    print("candidates count:", len(st.get("candidates") or []))
    print("market_status:", st.get("market_status"))

    # 5. Current decision
    print("\n--- CURRENT DECISION ---")
    cd = get("/api/v1/scanner/current-decision")
    print("state:", cd.get("state"))
    print("status:", cd.get("status"))
    print("marketStatus:", cd.get("marketStatus"))
    print("symbol:", cd.get("symbol"))
    print("action:", cd.get("action"))
    print("probability:", cd.get("probability"))
    print("confidence:", cd.get("confidence"))
    print("brainScore:", cd.get("brainScore"))
    print("scannerScore:", cd.get("scannerScore"))
    print("risk:", cd.get("risk"))
    print("liquidity:", cd.get("liquidity"))
    print("eventName:", cd.get("eventName"))
    print("lastUpdated:", cd.get("lastUpdated"))
    print("rejectedBy:", cd.get("rejectedBy"))
    print("traceId:", cd.get("traceId"))

    # 6. Scanner candidates endpoint
    print("\n--- SCANNER CANDIDATES ---")
    cands = get("/api/v1/scanner/candidates")
    if isinstance(cands, list):
        print("candidates:", len(cands))
        for c in cands[:3]:
            print("  ", {k: c.get(k) for k in ("symbol", "score", "shadow", "candidate_id")})
    else:
        print(json.dumps(cands, indent=1)[:1500])

    # 7. Database diagnostics
    print("\n--- DATABASE ---")
    db = get("/debug/database")
    print(json.dumps(db, indent=1)[:1500])


if __name__ == "__main__":
    main()
