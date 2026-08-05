"""Gather runtime evidence for the empty Trading Cockpit root causes.

Proves (without modifying code):
1. Which SQLite DB file feature_store DB_PATH resolves to.
2. Whether that DB exists and what feature_state is stored in recent snapshots.
3. Whether Layer 4 state_store has reached READY in-process.
4. Whether the scanner processes any FEATURE_VECTOR_UPDATED_EVENT.
"""
import json
import os
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

# 1. feature_store DB_PATH
sys.path.insert(0, str(ROOT / "backend_v2"))
from backend_v2.data.feature_store import DB_PATH, connect

print("=" * 70)
print("EVIDENCE 1: feature_store.DB_PATH")
print("=" * 70)
print("DB_PATH:", DB_PATH)
print("DB exists:", DB_PATH.exists())

# 2. Inspect the resolved DB
print("\n" + "=" * 70)
print("EVIDENCE 2: Stored feature_state in resolved DB snapshots")
print("=" * 70)
try:
    with connect() as conn:
        rows = conn.execute(
            "SELECT symbol, latest_json, updated_at FROM AI_FEATURE_SNAPSHOTS "
            "ORDER BY updated_at DESC LIMIT 5"
        ).fetchall()
        print("Snapshot count (top 5):")
        for r in rows:
            payload = json.loads(r["latest_json"])
            fm = payload.get("feature_metadata") or {}
            fs = fm.get("feature_state")
            comp = payload.get("features", {}).get("completeness_score")
            print(f"  symbol={r['symbol']} feature_state={fs} completeness={comp} ts={r['updated_at']}")
except Exception as e:
    print("  ERROR:", e)

# 3. In-process state_store READY state
print("\n" + "=" * 70)
print("EVIDENCE 3: Layer 4 state_store in-process")
print("=" * 70)
try:
    from backend_v2.layer4_features.market_state_store import state_store
    print("  feature_state:", state_store.get_feature_state().value)
    print("  history_status:", state_store.get_history_status())
except Exception as e:
    print("  ERROR:", e)

# 4. Scanner debug counters via event bus introspection
print("\n" + "=" * 70)
print("EVIDENCE 4: Event bus subscribers on FEATURE_VECTOR_UPDATED_EVENT")
print("=" * 70)
try:
    from backend_v2.core.event_bus import event_bus
    subs = event_bus.subscribers.get("FEATURE_VECTOR_UPDATED_EVENT", [])
    print("  subscriber count:", len(subs))
    for cb in subs:
        inst = getattr(cb, "__self__", None)
        func = getattr(cb, "__func__", cb)
        print(f"  callback={func.__name__} instance={inst.__class__.__name__ if inst else None}")
except Exception as e:
    print("  ERROR:", e)
