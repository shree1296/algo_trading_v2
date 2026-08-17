import logging
from __future__ import annotations

import importlib
import inspect
import json
import os
import pkgutil
import re
import sys
import time
from pathlib import Path
from typing import Any


logger = logging.getLogger(__name__)
REPORT_PATH = "backend_v2/debug_reports/runtime_runtime_search.json"

KEYWORDS = [
    "filtered",
    "hard_reject",
    "execution_metrics",
    "_should_filter_candidate",
    "enhance_candidate",
    "handle_feature_vector",
    "continue",
    "append",
]

TARGET_MODULE_PREFIXES = [
    "backend_v2.",
]


def _write_report(path: str, payload: Any) -> None:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(out.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    tmp.replace(out)


def _try_get_source_lines(obj: Any) -> tuple[list[str] | None, str | None, str | None]:
    """Returns (lines, file, module_name)."""
    try:
        mod = obj
        if hasattr(obj, "__name__") and hasattr(obj, "__file__"):
            mod = obj
        src_file = getattr(mod, "__file__", None)
        if not src_file:
            return None, None, None
        try:
            lines = inspect.getsource(mod).splitlines()
            return lines, src_file, getattr(mod, "__name__", None)
        except Exception:
            # Fallback: read file if available
            try:
                p = Path(src_file)
                if p.exists() and p.is_file():
                    return p.read_text(encoding="utf-8", errors="replace").splitlines(), src_file, getattr(mod, "__name__", None)
            except Exception:
                return None, src_file, getattr(mod, "__name__", None)
    except Exception:
        return None, None, None

    return None, None, None


def _scan_lines_for_keywords(filename: str | None, lines: list[str], module_name: str | None) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for i, line in enumerate(lines, start=1):
        # Lightweight: keyword in line
        for kw in KEYWORDS:
            if kw in line:
                results.append(
                    {
                        "module": module_name,
                        "filename": filename,
                        "line": i,
                        "keyword": kw,
                        "text": line[:2000],
                    }
                )
                break
    return results


def main() -> None:
    started = time.time()

    # Only search already loaded modules to respect the runtime-only constraint.
    loaded_modules = list(sys.modules.values())

    # Additionally attempt import of target module names if missing.
    for name in (
        "backend_v2.layer4_features.feature_engine",
        "backend_v2.layer5_scanners.scanner_manager",
        "backend_v2.layer5_scanners.scanner_enhancer",
        "backend_v2.layer5_scanners.candidate_ranker",
        "backend_v2.layer6_probability.probability_engine",
        "backend_v2.layer7_signals.brain_engine",
        "backend_v2.layer7_signals.signal_generator",
        "backend_v2.layer9_execution.execution_engine",
        "backend_v2.core.event_bus",
    ):
        try:
            importlib.import_module(name)
        except Exception:
            logger.exception("P3-1: suppressed exception in runtime_runtime_search.py:108 function=<module>")

    seen = set()
    modules_to_scan = []
    for m in sys.modules.values():
        mod_name = getattr(m, "__name__", None)
        if not mod_name:
            continue
        if not any(mod_name.startswith(pref) for pref in TARGET_MODULE_PREFIXES):
            continue
        if mod_name in seen:
            continue
        seen.add(mod_name)
        modules_to_scan.append(m)

    payload: dict[str, Any] = {
        "generated_at_epoch": time.time(),
        "generated_at_iso": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "duration_sec": None,
        "keywords": KEYWORDS,
        "modules_scanned": len(modules_to_scan),
        "matches": [],
        "note": "Runtime search scans source for already-loaded backend_v2 modules (best-effort).",
    }

    for mod in modules_to_scan:
        mod_name = getattr(mod, "__name__", None)
        lines, file, _ = _try_get_source_lines(mod)
        if lines is None:
            continue
        try:
            matches = _scan_lines_for_keywords(file, lines, mod_name)
            payload["matches"].extend(matches)
        except Exception:
            continue

    payload["duration_sec"] = round(time.time() - started, 6)
    _write_report(REPORT_PATH, payload)
    print(f"Wrote: {REPORT_PATH}")


if __name__ == "__main__":
    main()

