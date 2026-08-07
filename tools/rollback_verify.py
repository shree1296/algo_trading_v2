"""Phase 1 rollback verification — Decision A compliance.

Checks that Phase 1 runtime modules are fully removed from the active
codebase (backend_v2) and preserved under phase1_patches/eventbus/.
No runtime leak: import backend_v2.eventbus must not resolve.
"""
from __future__ import annotations

import importlib.util
import os
import re
import sys

ROOT = r"c:/Users/Romala/algo_trading_v2"
BACKEND = os.path.join(ROOT, "backend_v2")
PATCHES = os.path.join(ROOT, "phase1_patches", "eventbus")

# Phase 1-specific references ONLY. The legacy event_bus (pre-existing runtime)
# is intentionally NOT matched — it is a separate, pre-existing architecture.
_PHASE1_REFS = re.compile(
    r"backend_v2\.eventbus|from\s+backend_v2\.eventbus|"
    r"get_enterprise_event_bus|get_enterprise_bus|"
    r"import\s+eventbus|import\s+backend_v2\.eventbus"
)

failures = []


def check_eventbus_package_removed() -> None:
    path = os.path.join(BACKEND, "eventbus")
    exists = os.path.isdir(path)
    print(f"[check] backend_v2/eventbus exists: {exists}")
    if exists:
        failures.append("backend_v2/eventbus still exists (should be removed)")


def check_eventbus_test_removed() -> None:
    path = os.path.join(BACKEND, "tests", "eventbus")
    exists = os.path.isdir(path)
    print(f"[check] backend_v2/tests/eventbus exists: {exists}")
    if exists:
        failures.append("backend_v2/tests/eventbus still exists (should be removed)")


def check_preserved_in_patches() -> None:
    if not os.path.isdir(PATCHES):
        failures.append("phase1_patches/eventbus missing")
        print("[check] phase1_patches/eventbus MISSING")
        return
    files = sorted(os.listdir(PATCHES))
    print(f"[check] phase1_patches/eventbus files: {files}")
    if not files:
        failures.append("phase1_patches/eventbus is empty")


def scan_backend_for_refs() -> None:
    hits = []
    for dirpath, _dirnames, filenames in os.walk(BACKEND):
        for name in filenames:
            if not name.endswith(".py"):
                continue
            full = os.path.join(dirpath, name)
            with open(full, "r", encoding="utf-8", errors="replace") as fh:
                for lineno, line in enumerate(fh, 1):
                    if _PHASE1_REFS.search(line):
                        hits.append(f"{os.path.relpath(full, ROOT)}:{lineno}: {line.strip()}")
    if hits:
        failures.append("Backend still references Phase 1 eventbus modules")
        print("[check] RESIDUAL Phase 1 eventbus references in backend_v2:")
        for h in hits:
            print("   ", h)
    else:
        print("[check] No Phase 1 eventbus references in backend_v2")


def check_import_does_not_resolve() -> None:
    sys.path.insert(0, ROOT)
    spec = importlib.util.find_spec("backend_v2.eventbus")
    found = spec is not None
    print(f"[check] import backend_v2.eventbus resolves: {found}")
    if found:
        failures.append("import backend_v2.eventbus still resolves (runtime leak)")


def check_backend_imports_clean() -> None:
    sys.path.insert(0, ROOT)
    try:
        import backend_v2.core.application  # noqa: F401
        import backend_v2.core.dependencies  # noqa: F401
        print("[check] backend_v2.core.application + dependencies import cleanly")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"backend_v2 import failed: {type(exc).__name__}: {exc}")
        print(f"[check] backend_v2 import FAILED: {type(exc).__name__}: {exc}")


def main() -> int:
    check_eventbus_package_removed()
    check_eventbus_test_removed()
    check_preserved_in_patches()
    scan_backend_for_refs()
    check_import_does_not_resolve()
    check_backend_imports_clean()

    print("\n==== RESULT ====")
    if failures:
        print("ROLLBACK INCOMPLETE — failures:")
        for f in failures:
            print("  -", f)
        return 1
    print("ROLLBACK COMPLETE — Decision A compliance verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
