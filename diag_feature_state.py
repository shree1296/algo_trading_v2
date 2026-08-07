"""Inspect the actual feature_state in stored feature vectors.

The scanner's handle_feature_vector returns early when feature_state != "READY",
and _event_count is only incremented AFTER that guard. So if feature_state is
not READY, events_received stays 0 even though events are flowing.

This script reads the AI_FEATURE_SNAPSHOTS / AI_FEATURE_HISTORY tables to check
what feature_state value is actually being stored/published.
"""
import glob
import json
import os
import sqlite3
import sys

# Known DB path from feature_store.py
try:
    from backend_v2.data.feature_store import DB_PATH as FEATURE_STORE_DB_PATH
    DB_PATH_KNOWN = str(FEATURE_STORE_DB_PATH)
    _KNOWN_FROM_MODULE = True
except Exception:
    DB_PATH_KNOWN = "backend_v2/storage/predictions.db"
    _KNOWN_FROM_MODULE = False

# Candidate DB files
candidates = []
for pattern in ["backend_v2/**/*.db", "data/**/*.db", "**/*.db", "**/*.sqlite*"]:
    candidates.extend(glob.glob(pattern, recursive=True))
candidates = [c for c in candidates if "backtest" not in c.lower()]

print("Candidate DB files:")
for c in candidates:
    print("  ", c)

db_path = None
if os.path.exists(DB_PATH_KNOWN):
    db_path = DB_PATH_KNOWN
    print(f"\nUsing known DB path: {db_path}")
else:
    for c in candidates:
        try:
            conn = sqlite3.connect(c)
            tables = [r[0] for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
            conn.close()
            if "AI_FEATURE_HISTORY" in tables or "AI_FEATURE_SNAPSHOTS" in tables:
                db_path = c
                print(f"\nFound feature DB: {c} with tables: {tables[:10]}")
                break
        except Exception as exc:
            print(f"  error checking {c}: {exc}")

if not db_path:
    print("\nNo feature DB found.")
    sys.exit(0)

conn = sqlite3.connect(db_path)
conn.row_factory = sqlite3.Row

# Check snapshots
try:
    rows = conn.execute(
        "SELECT symbol, latest_json, updated_at FROM AI_FEATURE_SNAPSHOTS LIMIT 3").fetchall()
    print(f"\nAI_FEATURE_SNAPSHOTS count: {len(rows)}")
    for row in rows:
        vec = json.loads(row["latest_json"])
        meta = vec.get("feature_metadata", {})
        print(f"  symbol={row['symbol']}")
        print(f"    feature_state={meta.get('feature_state')}")
        print(f"    history_status={meta.get('history_status')}")
        print(f"    feature_available={meta.get('feature_available')}")
        print(f"    completeness={vec.get('features', {}).get('completeness_score')}")
except Exception as e:
    print(f"  error reading snapshots: {e}")

# Check history sample
try:
    rows = conn.execute(
        "SELECT symbol, features_json FROM AI_FEATURE_HISTORY ORDER BY id DESC LIMIT 3").fetchall()
    print(f"\nAI_FEATURE_HISTORY rows fetched: {len(rows)}")
    for row in rows:
        feat = json.loads(row["features_json"])
        print(f"  symbol={row['symbol']} completeness={feat.get('completeness_score')} "
              f"regime={feat.get('regime')} pcr={feat.get('pcr')}")
except Exception as e:
    print(f"  error reading history: {e}")

# Count total
try:
    total = conn.execute("SELECT COUNT(*) FROM AI_FEATURE_HISTORY").fetchone()[0]
    print(f"\nTotal AI_FEATURE_HISTORY rows: {total}")
except Exception as e:
    print(f"  error: {e}")

conn.close()
