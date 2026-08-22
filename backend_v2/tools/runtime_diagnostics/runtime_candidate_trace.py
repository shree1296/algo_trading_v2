from __future__ import annotations
import logging

import gc
import importlib
import json
import os
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable


logger = logging.getLogger(__name__)
REPORT_PATH = "backend_v2/debug_reports/runtime_candidate_trace.jsonl"

TARGET_METHODS_TO_TRACE = {
    "handle_feature_vector",
    "enhance_candidate",
    "_should_filter_candidate",
    "predict",
    "score",
    "generate",
    "execute",
}

TARGET_MODULES = [
    "backend_v2.layer4_features.feature_engine",
    "backend_v2.layer5_scanners.scanner_manager",
    "backend_v2.layer5_scanners.scanner_enhancer",
    "backend_v2.layer5_scanners.candidate_ranker",
    "backend_v2.layer6_probability.probability_engine",
    "backend_v2.layer7_signals.brain_engine",
    "backend_v2.layer7_signals.signal_generator",
    "backend_v2.layer9_execution.execution_engine",
]

# Candidate selection policy
# - by_first_method_entry (default): first time we see a suitable method call that includes a dict candidate
# - by_env_object_id: if TRACED_OBJECT_ID is set, only trace objects with that id


def _now_ms() -> float:
    return time.perf_counter() * 1000.0


def _safe_obj_id(x: Any) -> int | None:
    try:
        return id(x) if isinstance(x, object) else None
    except Exception:
        return None


def _candidate_state_summary(candidate: Any) -> dict[str, Any]:
    if not isinstance(candidate, dict):
        return {"type": type(candidate).__name__, "repr": repr(candidate)[:2000]}
    # candidate before/after: ids + key values
    keys = list(candidate.keys())
    summary_keys = keys[:60]
    return {
        "type": "dict",
        "keys_sample": summary_keys,
        "hard_reject": candidate.get("hard_reject"),
        "filtered": candidate.get("filtered"),
        "score": candidate.get("score"),
        "symbol": candidate.get("symbol"),
        "execution_metrics": candidate.get("execution_metrics"),
        "reason": candidate.get("filter_reason") or candidate.get("reason"),
        "risks": candidate.get("risks"),
        "patterns": candidate.get("patterns"),
        "enhancement_explanation": candidate.get("enhancement_explanation"),
        "id": id(candidate),
    }


def _write_jsonl_line(path: str, obj: dict[str, Any]) -> None:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("a", encoding="utf-8") as f:
        f.write(json.dumps(obj, default=str) + "\n")


def _patch_callable(obj: Any, method_name: str, trace_label: str, state: dict[str, Any]) -> None:
    if not hasattr(obj, method_name):
        return

    orig = getattr(obj, method_name)
    if not callable(orig):
        return

    def wrapper(*args: Any, **kwargs: Any):  # type: ignore[misc]
        if state.get("done"):
            return orig(*args, **kwargs)

        # object selection
        traced_id = state.get("traced_object_id")
        if traced_id is not None and id(obj) != traced_id:
            return orig(*args, **kwargs)

        entry_time = _now_ms()
        # Try locate a candidate dict argument
        candidate_in = None
        for a in args:
            if isinstance(a, dict):
                candidate_in = a
                break
        candidate_out = None

        record_entry = {
            "label": trace_label,
            "event": "ENTRY",
            "method": method_name,
            "target_object_id": id(obj),
            "target_class": obj.__class__.__module__ + "." + obj.__class__.__qualname__,
            "time_ms": entry_time,
            "candidate_before": _candidate_state_summary(candidate_in) if candidate_in is not None else None,
            "input_object_ids": {
                "args": [id(a) if isinstance(a, object) else None for a in args],
                "kwargs_keys": list(kwargs.keys()),
            },
            "hard_reject": (candidate_in or {}).get("hard_reject") if isinstance(candidate_in, dict) else None,
            "filtered": (candidate_in or {}).get("filtered") if isinstance(candidate_in, dict) else None,
            "filtered_expected": bool((candidate_in or {}).get("hard_reject")) if isinstance(candidate_in, dict) else None,
        }
        _write_jsonl_line(state["report_path"], record_entry)

        try:
            result = orig(*args, **kwargs)
        except Exception as e:
            exit_time = _now_ms()
            _write_jsonl_line(
                state["report_path"],
                {
                    "label": trace_label,
                    "event": "EXIT",
                    "method": method_name,
                    "target_object_id": id(obj),
                    "time_ms": exit_time,
                    "duration_ms": round(exit_time - entry_time, 3),
                    "error": f"{type(e).__name__}: {e}",
                },
            )
            raise

        exit_time = _now_ms()
        if isinstance(result, dict):
            candidate_out = result

        record_exit = {
            "label": trace_label,
            "event": "EXIT",
            "method": method_name,
            "target_object_id": id(obj),
            "time_ms": exit_time,
            "duration_ms": round(exit_time - entry_time, 3),
            "candidate_after": _candidate_state_summary(candidate_out) if candidate_out is not None else None,
            "hard_reject": (candidate_out or {}).get("hard_reject") if isinstance(candidate_out, dict) else None,
            "filtered": (candidate_out or {}).get("filtered") if isinstance(candidate_out, dict) else None,
            "execution_metrics": (candidate_out or {}).get("execution_metrics") if isinstance(candidate_out, dict) else None,
            "return_object_id": id(result) if isinstance(result, object) else None,
            "return_value_repr": repr(result)[:2000] if result is not None else None,
        }
        _write_jsonl_line(state["report_path"], record_exit)

        # Candidate tracing termination: once we observe one full end-to-end we stop.
        # We approximate by marking done after first method wrap we see that returns a dict with a symbol.
        if isinstance(candidate_out, dict) and (candidate_out.get("symbol") or candidate_out.get("metadata")):
            state["done"] = True

        return result

    # Bind wrapper to instance attribute (works for methods)
    setattr(obj, method_name, wrapper)


def _discover_instances() -> list[Any]:
    insts: list[Any] = []
    for o in gc.get_objects():
        try:
            name = o.__class__.__name__
        except Exception:
            continue
        if name in {
            "ScannerManager",
            "ScannerEnhancer",
            "CandidateRanker",
            "ProbabilityEngine",
            "BrainEngine",
            "SignalGenerator",
            "ExecutionEngine",
        }:
            insts.append(o)
    return insts


def main() -> None:
    # Cleanup old report for deterministic runs
    out = Path(REPORT_PATH)
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        if out.exists():
            out.unlink()
    except Exception:
        logger.exception("P3-1: suppressed exception in runtime_candidate_trace.py:204 function=<module>")

    state: dict[str, Any] = {
        "report_path": REPORT_PATH,
        "done": False,
        "traced_object_id": int(os.environ["TRACED_OBJECT_ID"]) if os.environ.get("TRACED_OBJECT_ID") else None,
    }

    instances = _discover_instances()
    by_method: list[tuple[Any, str]] = []

    # Patch only relevant method names if present
    for obj in instances:
        for m in TARGET_METHODS_TO_TRACE:
            if hasattr(obj, m) and callable(getattr(obj, m, None)):
                by_method.append((obj, m))

    # Always patch handle_feature_vector/enhance_candidate/execute when present
    patched = 0
    for obj, m in by_method:
        trace_label = obj.__class__.__name__ + "." + m
        _patch_callable(obj, m, trace_label=trace_label, state=state)
        patched += 1

    head = {
        "event": "TRACE_SETUP",
        "patched_wrappers": patched,
        "traced_object_id": state["traced_object_id"],
        "instances_found": len(instances),
        "generated_at_epoch": time.time(),
    }
    _write_jsonl_line(REPORT_PATH, head)
    print(f"Wrote: {REPORT_PATH}")


if __name__ == "__main__":
    main()

