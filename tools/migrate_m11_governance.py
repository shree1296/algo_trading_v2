"""M1.1 — Governance Consolidation migration.

Move engine_contract, engine_registry, dependency_graph from
backend_v2/engines/ into backend_v2/layer15_governance/.

Additive-first: read source -> write canonical target -> update importers ->
delete source duplicate. No business-logic change.

Rollback: restore the three files to backend_v2/engines/ and revert the
import edits in the files listed below.
"""

from __future__ import annotations

import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(ROOT, "backend_v2", "engines")
DST_DIR = os.path.join(ROOT, "backend_v2", "layer15_governance")

FILES = ["engine_contract.py", "engine_registry.py", "dependency_graph.py"]

# Importers to update: (path, old, new)
IMPORT_EDITS = [
    # tools/smoke_engines.py
    (
        os.path.join(ROOT, "tools", "smoke_engines.py"),
        "from backend_v2.engines.engine_contract import ",
        "from backend_v2.layer15_governance.engine_contract import ",
    ),
    (
        os.path.join(ROOT, "tools", "smoke_engines.py"),
        "from backend_v2.engines.engine_registry import EngineRegistry",
        "from backend_v2.layer15_governance.engine_registry import EngineRegistry",
    ),
    (
        os.path.join(ROOT, "tools", "smoke_engines.py"),
        "from backend_v2.engines.dependency_graph import ",
        "from backend_v2.layer15_governance.dependency_graph import ",
    ),
    # backend_v2/core/dependencies.py
    (
        os.path.join(ROOT, "backend_v2", "core", "dependencies.py"),
        "from backend_v2.engines.engine_registry import EngineRegistry",
        "from backend_v2.layer15_governance.engine_registry import EngineRegistry",
    ),
    # tests/engines/test_engine_registry.py
    (
        os.path.join(ROOT, "backend_v2", "tests", "engines", "test_engine_registry.py"),
        "from backend_v2.engines.engine_contract import EngineContract",
        "from backend_v2.layer15_governance.engine_contract import EngineContract",
    ),
    (
        os.path.join(ROOT, "backend_v2", "tests", "engines", "test_engine_registry.py"),
        "from backend_v2.engines.engine_registry import EngineRegistry",
        "from backend_v2.layer15_governance.engine_registry import EngineRegistry",
    ),
    # tests/engines/test_dependency_graph.py
    (
        os.path.join(ROOT, "backend_v2", "tests", "engines", "test_dependency_graph.py"),
        "from backend_v2.engines.dependency_graph import ",
        "from backend_v2.layer15_governance.dependency_graph import ",
    ),
    # tests/engines/test_engine_contract.py
    (
        os.path.join(ROOT, "backend_v2", "tests", "engines", "test_engine_contract.py"),
        "from backend_v2.engines.engine_contract import (",
        "from backend_v2.layer15_governance.engine_contract import (",
    ),
    # tests/engines/test_execution_coordinator.py
    (
        os.path.join(ROOT, "backend_v2", "tests", "engines", "test_execution_coordinator.py"),
        "from backend_v2.engines.engine_contract import EngineContract",
        "from backend_v2.layer15_governance.engine_contract import EngineContract",
    ),
    (
        os.path.join(ROOT, "backend_v2", "tests", "engines", "test_execution_coordinator.py"),
        "from backend_v2.engines.engine_registry import EngineRegistry",
        "from backend_v2.layer15_governance.engine_registry import EngineRegistry",
    ),
]


def main() -> None:
    os.makedirs(DST_DIR, exist_ok=True)

    # 1. Copy source -> canonical target (additive).
    for fname in FILES:
        src = os.path.join(SRC_DIR, fname)
        dst = os.path.join(DST_DIR, fname)
        if not os.path.exists(src):
            print(f"SKIP (missing source): {src}")
            continue
        shutil.copy2(src, dst)
        print(f"COPIED {src} -> {dst}")

    # 2. Update importers.
    for path, old, new in IMPORT_EDITS:
        if not os.path.exists(path):
            print(f"SKIP (missing importer): {path}")
            continue
        with open(path, "r", encoding="utf-8") as fh:
            content = fh.read()
        if old not in content:
            print(f"WARN (old not found): {path} :: {old}")
            continue
        content = content.replace(old, new)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(content)
        print(f"UPDATED {path}")

    # 3. Delete source duplicates after successful copy+update.
    for fname in FILES:
        src = os.path.join(SRC_DIR, fname)
        if os.path.exists(src):
            os.remove(src)
            print(f"DELETED {src}")

    print("M1.1 migration complete.")


if __name__ == "__main__":
    main()
