"""Restore the Phase 1 Event Bus package from phase1_patches/ to backend_v2/eventbus/.

Step 1 of the approved Phase 1 plan. Copy all 16 modules (additive restore).
"""

from __future__ import annotations

import os
import shutil

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(PROJECT_ROOT, "phase1_patches", "eventbus")
DST = os.path.join(PROJECT_ROOT, "backend_v2", "eventbus")

EXPECTED = [
    "__init__.py",
    "bus.py",
    "dead_letter.py",
    "envelope.py",
    "event_contract_registry.py",
    "event_store.py",
    "idempotency.py",
    "instance.py",
    "metrics.py",
    "ordering.py",
    "partition.py",
    "replay.py",
    "retry.py",
    "router.py",
    "snapshot.py",
    "subscriptions.py",
]


def main() -> int:
    if not os.path.isdir(SRC):
        print(f"[error] source patch dir not found: {SRC}")
        return 1
    os.makedirs(DST, exist_ok=True)
    copied = 0
    missing = []
    for name in EXPECTED:
        src_path = os.path.join(SRC, name)
        dst_path = os.path.join(DST, name)
        if not os.path.exists(src_path):
            missing.append(name)
            continue
        shutil.copy2(src_path, dst_path)
        copied += 1
        print(f"[copy] {name}")
    print("----")
    print(f"copied={copied} expected={len(EXPECTED)}")
    if missing:
        print(f"[warn] missing in patch: {missing}")
        return 1
    print("RESTORE OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
