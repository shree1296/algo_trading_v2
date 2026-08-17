import logging
from __future__ import annotations

import importlib
import inspect
import json
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable


logger = logging.getLogger(__name__)
REPORT_PATH = "backend_v2/debug_reports/runtime_source_verification.json"

TARGET_MODULES = {
    "feature_engine": "backend_v2.layer4_features.feature_engine",
    "scanner_manager": "backend_v2.layer5_scanners.scanner_manager",
    "scanner_enhancer": "backend_v2.layer5_scanners.scanner_enhancer",
    "candidate_ranker": "backend_v2.layer5_scanners.candidate_ranker",
    "probability_engine": "backend_v2.layer6_probability.probability_engine",
    "brain_engine": "backend_v2.layer7_signals.brain_engine",
    "signal_generator": "backend_v2.layer7_signals.signal_generator",
    "execution_engine": "backend_v2.layer9_execution.execution_engine",
}

TARGET_METHODS = {
    # Exact names required by the prompt
    "handle_feature_vector",
    "enhance_candidate",
    "_should_filter_candidate",
    "predict",
    "score",
    "generate",
    "execute",
}

# Candidate class names; we will also try to resolve by scanning module attributes.
TARGET_CLASS_NAMES = {
    "FeatureEngine": "backend_v2.layer4_features.feature_engine",
    "ScannerManager": "backend_v2.layer5_scanners.scanner_manager",
    "ScannerEnhancer": "backend_v2.layer5_scanners.scanner_enhancer",
    "CandidateRanker": "backend_v2.layer5_scanners.candidate_ranker",
    "ProbabilityEngine": "backend_v2.layer6_probability.probability_engine",
    "BrainEngine": "backend_v2.layer7_signals.brain_engine",
    "SignalGenerator": "backend_v2.layer7_signals.signal_generator",
    "ExecutionEngine": "backend_v2.layer9_execution.execution_engine",
}


def _write_report(path: str, payload: Any) -> None:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(out.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    tmp.replace(out)


def _sha256_file(path: str) -> str | None:
    try:
        import hashlib

        p = Path(path)
        if not p.exists() or not p.is_file():
            return None
        h = hashlib.sha256()
        with p.open("rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
        return h.hexdigest()
    except Exception:
        return None


def _method_dump(method: Callable[..., Any]) -> dict[str, Any]:
    d: dict[str, Any] = {}
    d["signature"] = None
    try:
        d["signature"] = str(inspect.signature(method))
    except Exception as e:
        d["signature_error"] = f"{type(e).__name__}: {e}"

    for fn in (
        ("source", inspect.getsource),
        ("file", inspect.getfile),
        ("sourcefile", inspect.getsourcefile),
    ):
        key = fn[0]
        try:
            val = fn[1](method)
        except Exception as e:
            d[f"{key}_error"] = f"{type(e).__name__}: {e}"
        else:
            d[key] = val

    try:
        code = getattr(method, "__code__", None)
        if code is not None:
            d["code_object_filename"] = getattr(code, "co_filename", None)
            d["first_line_no"] = getattr(code, "co_firstlineno", None)
    except Exception as e:
        d["code_object_error"] = f"{type(e).__name__}: {e}"

    # First line number using inspect if possible
    try:
        _, first = inspect.getsourcelines(method)
        d["inspect_getsourcelines_first_line"] = first
    except Exception as e:
        d["getsourcelines_error"] = f"{type(e).__name__}: {e}"

    return d


def _resolve_classes_from_module(mod: Any) -> list[type[Any]]:
    out: list[type[Any]] = []
    try:
        for name in dir(mod):
            try:
                attr = getattr(mod, name)
            except Exception:
                continue
            if isinstance(attr, type):
                out.append(attr)
    except Exception:
        logger.exception("P3-1: suppressed exception in runtime_source_verification.py:126 function=<module>")
    return out


def _find_method_on_class(cls: type[Any], method_name: str) -> tuple[bool, Any]:
    # Prefer attribute on the class
    try:
        if not hasattr(cls, method_name):
            return False, None
        return True, getattr(cls, method_name)
    except Exception:
        return False, None


def main() -> None:
    started = time.time()
    payload: dict[str, Any] = {
        "generated_at_epoch": time.time(),
        "generated_at_iso": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "duration_sec": None,
        "python_executable": sys.executable,
        "target_methods": sorted(TARGET_METHODS),
        "results": {},
    }

    for module_key, module_name in TARGET_MODULES.items():
        mod_res: dict[str, Any] = {
            "module_imported": False,
            "module_error": None,
            "module_file": None,
            "methods": {},
        }
        try:
            mod = importlib.import_module(module_name)
            mod_res["module_imported"] = True
            mod_res["module_file"] = getattr(mod, "__file__", None)
            # Determine candidate classes
            candidates: list[type[Any]] = []
            # If a class with expected name exists, prioritize it.
            expected_class_name = None
            for k, v in TARGET_CLASS_NAMES.items():
                if v == module_name:
                    expected_class_name = k
                    break
            if expected_class_name and hasattr(mod, expected_class_name):
                c = getattr(mod, expected_class_name)
                if isinstance(c, type):
                    candidates.append(c)
            # Also scan module for any class that defines the method.
            scanned = _resolve_classes_from_module(mod)
            candidates.extend([c for c in scanned if c not in candidates])

            for mname in TARGET_METHODS:
                found_any = False
                per_class: list[dict[str, Any]] = []
                for cls in candidates:
                    ok, meth = _find_method_on_class(cls, mname)
                    if not ok or meth is None:
                        continue
                    found_any = True
                    entry: dict[str, Any] = {
                        "class": f"{cls.__module__}.{cls.__qualname__}",
                        "method": mname,
                    }
                    try:
                        entry["dump"] = _method_dump(meth)
                    except Exception as e:
                        entry["dump_error"] = f"{type(e).__name__}: {e}"
                    per_class.append(entry)
                if not found_any:
                    mod_res["methods"][mname] = {"found": False}
                else:
                    mod_res["methods"][mname] = {"found": True, "implementations": per_class}

        except Exception as e:
            mod_res["module_imported"] = False
            mod_res["module_error"] = f"{type(e).__name__}: {e}"

        payload["results"][module_key] = mod_res

    payload["duration_sec"] = round(time.time() - started, 6)
    _write_report(REPORT_PATH, payload)
    print(f"Wrote: {REPORT_PATH}")


if __name__ == "__main__":
    main()

