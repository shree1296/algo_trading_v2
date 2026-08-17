import logging
from __future__ import annotations

import gc
import json
import os
import sys
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any


logger = logging.getLogger(__name__)
REPORT_PATH = "backend_v2/debug_reports/runtime_object_graph.json"

TARGET_CLASS_QUALIFIERS = {
    # Use names only; runtime modules may alias/reshape.
    "ScannerManager",
    "ScannerEnhancer",
    "CandidateRanker",
    "ProbabilityEngine",
    "BrainEngine",
    "SignalGenerator",
    "ExecutionEngine",
}


def _safe_str(x: Any, limit: int = 12000) -> str:
    try:
        s = repr(x)
    except Exception:
        s = f"<{type(x).__name__}>"
    if len(s) > limit:
        return s[:limit] + f"...[truncated {len(s)-limit} chars]"
    return s


def _first_line_info_from_obj(obj: Any) -> dict[str, Any] | None:
    try:
        import inspect

        try:
            f = inspect.getfile(obj.__class__)
        except Exception:
            f = None
        if not f:
            return None
        return {"class_file": f, "class_file_sha256": None}
    except Exception:
        return None


def _describe_object(obj: Any, max_attr: int = 200) -> dict[str, Any]:
    cls = obj.__class__
    data: dict[str, Any] = {
        "id": id(obj),
        "type": f"{cls.__module__}.{cls.__qualname__}",
        "class": cls.__name__,
        "module": cls.__module__,
        "has_dict": hasattr(obj, "__dict__"),
        "dir_sample": [],
        "attributes": {},
    }

    try:
        d = vars(obj) if hasattr(obj, "__dict__") else {}
    except Exception:
        d = {}

    keys = list(d.keys())
    data["dir_sample"] = list(dir(obj))[:80]

    for k in keys[:max_attr]:
        try:
            v = d.get(k)
            data["attributes"][k] = {
                "type": type(v).__name__,
                "id": id(v) if isinstance(v, object) else None,
                "repr": _safe_str(v, limit=8000),
            }
        except Exception as e:
            data["attributes"][k] = {"error": f"{type(e).__name__}: {e}"}

    return data


def _dump_rels(obj: Any, depth: int = 2, max_children: int = 40) -> dict[str, Any]:
    """Recursive relationships via referents only (safe-ish bound)."""
    def rec(o: Any, d: int, seen: set[int]) -> dict[str, Any]:
        if d < 0:
            return {"id": id(o), "truncated": True}
        oid = id(o)
        if oid in seen:
            return {"id": oid, "cycle": True}
        seen.add(oid)

        info = {
            "id": oid,
            "type": f"{o.__class__.__module__}.{o.__class__.__qualname__}",
            "referents": [],
        }
        try:
            refs = gc.get_referents(o)
        except Exception:
            refs = []

        # Bound and filter to objects only
        children = [r for r in refs if isinstance(r, object)]
        children = children[:max_children]
        for child in children:
            info["referents"].append(rec(child, d - 1, seen))
        return info

    return rec(obj, depth, set())


def _select_instances() -> list[Any]:
    wanted: list[Any] = []
    for o in gc.get_objects():
        try:
            name = o.__class__.__name__
        except Exception:
            continue
        if name in TARGET_CLASS_QUALIFIERS:
            wanted.append(o)
    return wanted


def _write_report(path: str, payload: Any) -> None:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(out.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    tmp.replace(out)


def main() -> None:
    started = time.time()
    instances = _select_instances()

    # Optional: limit quantity to avoid huge dumps
    env_limit = os.environ.get("MAX_OBJECTS")
    if env_limit:
        try:
            limit = int(env_limit)
            instances = instances[: max(1, limit)]
        except Exception:
            logger.exception("P3-1: suppressed exception in runtime_object_graph.py:148 function=<module>")

    payload: dict[str, Any] = {
        "generated_at_epoch": time.time(),
        "generated_at_iso": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "duration_sec": round(time.time() - started, 6),
        "python_executable": sys.executable,
        "target_classes": sorted(TARGET_CLASS_QUALIFIERS),
        "found_instances": [],
        "gc_total_objects": None,
        "note": "Dump uses gc.get_objects(); referents recursion is bounded by env vars.",
    }

    try:
        payload["gc_total_objects"] = len(gc.get_objects())
    except Exception:
        payload["gc_total_objects"] = None

    depth = int(os.environ.get("OBJ_REL_DEPTH", "2"))
    max_children = int(os.environ.get("OBJ_MAX_CHILDREN", "25"))

    for obj in instances:
        try:
            entry: dict[str, Any] = {
                "object": _describe_object(obj),
                "referent_graph": _dump_rels(obj, depth=depth, max_children=max_children),
            }
        except Exception as e:
            entry = {"object": {"id": id(obj), "error": f"{type(e).__name__}: {e}"}}
        payload["found_instances"].append(entry)

    _write_report(REPORT_PATH, payload)
    print(f"Wrote: {REPORT_PATH}")


if __name__ == "__main__":
    main()

