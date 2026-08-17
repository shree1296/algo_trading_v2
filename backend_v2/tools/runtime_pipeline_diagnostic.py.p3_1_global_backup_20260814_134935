import logging
from __future__ import annotations

logger = logging.getLogger(__name__)
"""Standalone runtime pipeline diagnostic (backend_v2).

This script DOES NOT modify production code and DOES NOT change any business logic.
It inspects the current running system by importing the backend modules and reading
their live in-memory objects where possible.

Report outputs:
  - backend_v2/debug_reports/runtime_pipeline_report.txt
  - backend_v2/debug_reports/runtime_pipeline_report.json

Usage:
  python backend_v2/tools/runtime_pipeline_diagnostic.py
"""

import gc
import hashlib
import importlib
import inspect
import json
import os
import sys
import time
import traceback
from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, List, Optional, Tuple

# Ensure project root is importable so `import backend_v2...` works regardless of CWD.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


try:
    import threading
except Exception:  # pragma: no cover
    threading = None


# ------------------------------
# Paths / output
# ------------------------------

WORKSPACE_ROOT = Path(__file__).resolve().parents[1]
DEBUG_REPORT_DIR = WORKSPACE_ROOT / "debug_reports"
DEBUG_REPORT_DIR.mkdir(parents=True, exist_ok=True)
REPORT_TXT = DEBUG_REPORT_DIR / "runtime_pipeline_report.txt"
REPORT_JSON = DEBUG_REPORT_DIR / "runtime_pipeline_report.json"


# ------------------------------
# Helpers
# ------------------------------

def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _safe_repr(obj: Any, max_len: int = 12000) -> str:
    try:
        s = repr(obj)
    except Exception:
        s = f"<unrepr-able {type(obj).__name__}>"
    if len(s) > max_len:
        return s[: max_len - 20] + f"...<truncated {len(s) - (max_len - 20)} chars>"
    return s


def _sha256_file(path: Path) -> Optional[str]:
    try:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
        return h.hexdigest()
    except Exception:
        return None


def _file_meta(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {"exists": False}
    try:
        st = path.stat()
        return {
            "exists": True,
            "size_bytes": st.st_size,
            "mtime_iso": datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).isoformat(),
            "ctime_iso": datetime.fromtimestamp(st.st_ctime, tz=timezone.utc).isoformat(),
            "sha256": _sha256_file(path),
        }
    except Exception as e:
        return {"exists": True, "error": str(e)}


def _is_nan(x: Any) -> bool:
    try:
        return x != x  # NaN is not equal to itself
    except Exception:
        return False


def _classify_feature_value(v: Any) -> Dict[str, Any]:
    # Mark Missing / None / NaN / Invalid
    if v is None:
        return {"value": None, "marker": "None"}
    if isinstance(v, float) and _is_nan(v):
        return {"value": v, "marker": "NaN"}
    # JSON-serializable? if not, label invalid
    try:
        json.dumps(v)
        return {"value": v, "marker": "OK"}
    except Exception:
        # Try to stringify
        try:
            return {"value": _safe_repr(v, 2000), "marker": "Invalid"}
        except Exception:
            return {"value": "<unserializable>", "marker": "Invalid"}


def _module_abs_file(mod: ModuleType) -> Optional[str]:
    try:
        return getattr(mod, "__file__", None)
    except Exception:
        return None


# ------------------------------
# Section 1: System information
# ------------------------------

def collect_system_information() -> Dict[str, Any]:
    report: Dict[str, Any] = {}

    report["cwd"] = os.getcwd()
    report["python_executable"] = sys.executable
    report["python_version"] = sys.version
    report["sys_path"] = list(sys.path)
    report["PYTHONPATH"] = os.environ.get("PYTHONPATH")

    # Git branch / commit hash (best-effort)
    git_info: Dict[str, Any] = {}
    try:
        # We cannot assume git CLI exists; use .git files if present.
        repo_root = WORKSPACE_ROOT.resolve()
        dot_git = repo_root / ".git"
        if dot_git.exists() and dot_git.is_file():
            # worktree submodule pointer
            git_info["note"] = ".git is file; using git CLI may be needed"
        # Best effort via git command
        import subprocess

        completed = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            timeout=4,
            check=False,
        )
        if completed.returncode == 0:
            git_info["branch"] = completed.stdout.strip()

        completed = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            timeout=4,
            check=False,
        )
        if completed.returncode == 0:
            git_info["commit_hash"] = completed.stdout.strip()
    except Exception as e:
        git_info["error"] = str(e)

    report["git"] = git_info

    # backend_v2 absolute location and known modules
    report["backend_v2_abs"] = str(WORKSPACE_ROOT.resolve())

    target_modules = {
        "ScannerManager": "backend_v2.layer5_scanners.scanner_manager",
        "ScannerEnhancer": "backend_v2.layer5_scanners.scanner_enhancer",
        "CandidateRanker": "backend_v2.layer5_scanners.candidate_ranker",
        "Probability Engine": "backend_v2.layer6_probability.probability_engine",
        "Brain Engine": "backend_v2.layer7_signals.brain_engine",
        "Signal Generator": "backend_v2.layer7_signals.signal_generator",
        "Execution Engine": "backend_v2.layer9_execution.execution_engine",
        "Feature Engine": "backend_v2.layer4_features.feature_engine",
    }

    loaded_mods: Dict[str, Any] = {}
    for label, mod_name in target_modules.items():
        try:
            mod = importlib.import_module(mod_name)
            loaded_mods[label] = {
                "module_name": mod_name,
                "module__file__": _module_abs_file(mod),
            }
        except Exception as e:
            loaded_mods[label] = {"module_name": mod_name, "error": str(e)}

    report["runtime_module_files"] = loaded_mods

    # Print module.__file__ for every imported module.
    # NOTE: this can be large; still required by spec.
    imported: Dict[str, Any] = {}
    for name, mod in sorted(sys.modules.items(), key=lambda x: x[0]):
        if isinstance(mod, ModuleType):
            imported[name] = {
                "__file__": _module_abs_file(mod),
            }
        else:
            imported[name] = {"__file__": None, "type": str(type(mod))}

    report["imported_modules"] = imported

    return report


# ------------------------------
# Section 2: Build identification
# ------------------------------

def collect_build_identification() -> Dict[str, Any]:
    # Read every module and print: last modified, file size, SHA256
    # Interpreting "every module" as every imported module that has a real file.
    items: List[Dict[str, Any]] = []
    for name, mod in sys.modules.items():
        if not isinstance(mod, ModuleType):
            continue
        f = getattr(mod, "__file__", None)
        if not f:
            continue
        try:
            p = Path(f)
            if p.exists() and p.is_file():
                meta = _file_meta(p)
                meta["module"] = name
                meta["module__file__"] = f
                items.append(meta)
        except Exception:
            continue

    # de-dupe by file path
    seen = set()
    deduped = []
    for it in items:
        fp = it.get("module__file__")
        if fp in seen:
            continue
        seen.add(fp)
        deduped.append(it)

    return {"count": len(deduped), "files": deduped}


# ------------------------------
# Pipeline inspection
# ------------------------------


def _try_find_singleton(obj_type_name: str) -> Dict[str, Any]:
    # Best-effort: scan GC for objects whose class name matches.
    # This is inspection only.
    found: List[Dict[str, Any]] = []
    for o in gc.get_objects():
        try:
            if type(o).__name__ == obj_type_name:
                found.append({"id": id(o), "class": type(o).__name__, "module": type(o).__module__})
        except Exception:
            continue
    return {"type_name": obj_type_name, "matches": found}


def collect_layer_pipeline_trace() -> Dict[str, Any]:
    # The spec asks for Input object / Output object etc at every layer.
    # Without modifying production code, we can only report what is currently
    # present in runtime objects/state. We therefore:
    #   - Locate known runtime objects if already created.
    #   - Capture latest payload/trace already stored in ScannerManager (Layer5).
    #   - Capture module file paths/methods for expected pipeline nodes.
    #   - Record what is missing (no assumptions).

    result: Dict[str, Any] = {"symbol": None, "layers": {}}

    # One symbol only (latest processed symbol): attempt to read from ScannerManager
    symbol = None
    scn_mgr_matches = _try_find_singleton("ScannerManager")
    scanner_manager_obj = None
    if scn_mgr_matches.get("matches"):
        # choose first match
        scanner_manager_obj = next(
            (o for o in gc.get_objects() if type(o).__name__ == "ScannerManager"),
            None,
        )

    if scanner_manager_obj is not None:
        try:
            symbol = getattr(scanner_manager_obj, "_last_symbol_received", None)
        except Exception:
            symbol = None

    result["symbol"] = symbol

    # Layer 5 detailed decision tree exists in ScannerManager
    layers_to_collect = {
        5: ("backend_v2.layer5_scanners.scanner_manager", "ScannerManager"),
        # Others are best-effort; we only inspect file paths/instances present.
        0: ("backend_v2.layer0.layer0_guard", None),
        1: ("backend_v2.layer1_market.market_runtime", None),
        2: ("backend_v2.layer2_runtime.runtime_layer", None),
        3: ("backend_v2.layer3_optionchain.optionchain_engine", None),
        4: ("backend_v2.layer4_features.feature_engine", None),
        6: ("backend_v2.layer6_probability.probability_engine", None),
        7: ("backend_v2.layer7_signals.signal_pipeline", None),
        8: ("backend_v2.layer8_risk.risk_engine", None),
        9: ("backend_v2.layer9_execution.execution_engine", None),
        10: ("backend_v2.layer10_outcomes.outcome_manager", None),
        11: ("backend_v2.layer11_analytics.analytics_manager", None),
    }

    # Collect Layer 5 trace from ScannerManager state
    if scanner_manager_obj is not None:
        try:
            decision_tree = getattr(scanner_manager_obj, "_last_decision_tree", None)
            debug_snapshot = getattr(scanner_manager_obj, "_last_debug_snapshot", None)
            result["layers"][5] = {
                "module": scanner_manager_obj.__class__.__module__,
                "class": scanner_manager_obj.__class__.__name__,
                "id": id(scanner_manager_obj),
                "latest_decision_tree": decision_tree,
                "latest_debug_snapshot": debug_snapshot,
                "runtime_values": {
                    "event_count": getattr(scanner_manager_obj, "_event_count", None),
                    "scan_count": getattr(scanner_manager_obj, "_scan_count", None),
                    "candidate_count": getattr(scanner_manager_obj, "_candidate_count", None),
                    "filtered_count": getattr(scanner_manager_obj, "_filtered_count", None),
                    "published_count": getattr(scanner_manager_obj, "_published_count", None),
                    "last_symbol_received": getattr(scanner_manager_obj, "_last_symbol_received", None),
                    "last_timestamp_received": getattr(scanner_manager_obj, "_last_timestamp_received", None),
                },
            }
        except Exception as e:
            result["layers"][5] = {"error": str(e)}

    # For other layers, record missing (no runtime object discovered without assumptions)
    for layer_idx in range(0, 12):
        if layer_idx in result["layers"]:
            continue
        spec = layers_to_collect.get(layer_idx)
        mod_name = spec[0] if spec else None
        result["layers"][layer_idx] = {
            "note": "No live instance discovered without assumptions (read-only inspection).",
            "module_attempted": mod_name,
        }

    return result


# ------------------------------
# Feature vector inspection
# ------------------------------

def collect_feature_vector() -> Dict[str, Any]:
    # Use ScannerManager's last payload vector as best-available.
    scn_mgr_matches = _try_find_singleton("ScannerManager")
    scanner_manager_obj = None
    if scn_mgr_matches.get("matches"):
        scanner_manager_obj = next(
            (o for o in gc.get_objects() if type(o).__name__ == "ScannerManager"),
            None,
        )

    if scanner_manager_obj is None:
        return {"feature_vector": None, "error": "ScannerManager instance not found in memory"}

    payload = None
    try:
        payload = getattr(scanner_manager_obj, "_last_payload", None)
    except Exception:
        payload = None

    if not isinstance(payload, dict):
        return {"feature_vector": payload, "markers": {"_": "feature vector not a dict"}}

    vector: Dict[str, Any] = {}
    markers: Dict[str, Any] = {}
    for k, v in payload.items():
        vector[k] = v
        markers[k] = _classify_feature_value(v)

    return {"raw_feature_vector": vector, "markers": markers}


# ------------------------------
# Scanner output inspection (registered scanners)
# ------------------------------

def collect_scanner_output() -> Dict[str, Any]:
    scn_mgr_matches = _try_find_singleton("ScannerManager")
    scanner_manager_obj = None
    if scn_mgr_matches.get("matches"):
        scanner_manager_obj = next((o for o in gc.get_objects() if type(o).__name__ == "ScannerManager"), None)

    if scanner_manager_obj is None:
        return {"error": "ScannerManager instance not found in memory"}

    out: Dict[str, Any] = {
        "registered_scanners": [],
        "note": "Candidate-level scanner per-symbol IO is only available if live runtime populated internal history; otherwise fields are marked missing.",
    }

    try:
        registry = getattr(scanner_manager_obj, "registry", None)
        scanners = getattr(registry, "_scanners", {}) if registry is not None else {}
    except Exception:
        scanners = {}

    # We cannot reconstruct past per-scanner input/output without stored history.
    # So we only inspect scanner objects.
    for name, scanner in getattr(scanners, "items", lambda: [])():
        entry = {
            "scanner_name": name,
            "module": getattr(scanner, "__class__", type(scanner)).__module__,
            "scanner_class": type(scanner).__name__,
            "input_score": None,
            "output_score": None,
            "patterns_detected": None,
            "confidence": None,
            "candidate_created": None,
            "candidate_object": None,
        }
        out["registered_scanners"].append(entry)

    # Also attempt to read diagnostic rejections / watchlist / candidates
    try:
        out["diagnostic_rejections_last"] = getattr(scanner_manager_obj, "_diagnostic_rejections", None)
    except Exception:
        out["diagnostic_rejections_last"] = None

    try:
        out["candidates_last"] = getattr(scanner_manager_obj, "_candidates", None)
    except Exception:
        out["candidates_last"] = None

    return out


# ------------------------------
# Scanner enhancer inspection
# ------------------------------

def collect_scanner_enhancer() -> Dict[str, Any]:
    scn_mgr_matches = _try_find_singleton("ScannerManager")
    scanner_manager_obj = None
    if scn_mgr_matches.get("matches"):
        scanner_manager_obj = next((o for o in gc.get_objects() if type(o).__name__ == "ScannerManager"), None)

    if scanner_manager_obj is None:
        return {"error": "ScannerManager instance not found in memory"}

    enhancer = None
    try:
        enhancer = getattr(scanner_manager_obj, "enhancer", None)
    except Exception:
        enhancer = None

    out: Dict[str, Any] = {"enhancer": None}
    if enhancer is None:
        out["error"] = "No ScannerEnhancer instance on ScannerManager"
        return out

    out["enhancer"] = {
        "module": type(enhancer).__module__,
        "class": type(enhancer).__name__,
        "id": id(enhancer),
        "enhancement_examples": None,
    }

    # Candidate-specific before/after cannot be reconstructed without stored per-candidate enhancement.
    return out


# ------------------------------
# Candidate lifecycle
# ------------------------------

def collect_candidate_lifecycle() -> Dict[str, Any]:
    # Best-effort based on ScannerManager's stored events/results.
    scn_mgr_matches = _try_find_singleton("ScannerManager")
    scanner_manager_obj = None
    if scn_mgr_matches.get("matches"):
        scanner_manager_obj = next((o for o in gc.get_objects() if type(o).__name__ == "ScannerManager"), None)

    if scanner_manager_obj is None:
        return {"error": "ScannerManager instance not found in memory"}

    out: Dict[str, Any] = {
        "note": "Only ScannerManager-emitted lifecycle stages are inspectable without code instrumentation.",
        "events": [],
    }

    # Use _history and _results and _candidates for approximate lifecycle.
    try:
        history = getattr(scanner_manager_obj, "_history", [])
    except Exception:
        history = []

    try:
        results = getattr(scanner_manager_obj, "_results", [])
    except Exception:
        results = []

    # Candidate IDs: layer5 uses symbol/score but not explicit ID.
    # We'll still track by (symbol, score) as runtime keys only.
    for item in results:
        sym = item.get("symbol")
        score = item.get("score")
        out["events"].append({
            "candidate_key": {"symbol": sym, "score": score},
            "stage": "Candidate published (Layer5 => SCANNER_CANDIDATE_EVENT)",
            "timestamp": None,
        })

    out["diagnostic_rejections"] = getattr(scanner_manager_obj, "_diagnostic_rejections", None)
    out["published_payloads_tail"] = getattr(scanner_manager_obj, "_candidates", None)[-10:] if getattr(scanner_manager_obj, "_candidates", None) else None

    return out


# ------------------------------
# Ranker / Probability / Brain / Signal / Shadow / Execution
# ------------------------------

def collect_remaining_pipeline_nodes() -> Dict[str, Any]:
    # Without instrumentation, we can only provide module file locations and whether live objects exist.
    node_names = {
        "CandidateRanker": ("backend_v2.layer5_scanners.candidate_ranker", "CandidateRanker"),
        "ProbabilityEngine": ("backend_v2.layer6_probability.probability_engine", None),
        "BrainEngine": ("backend_v2.layer7_signals.brain_engine", None),
        "SignalGenerator": ("backend_v2.layer7_signals.signal_generator", None),
        "ShadowPrediction": ("backend_v2.layer10_outcomes.prediction_lifecycle_manager", None),
        "ExecutionEngine": ("backend_v2.layer9_execution.execution_engine", None),
    }

    out: Dict[str, Any] = {}

    # ScannerManager may already have ranker.
    try:
        scn_mgr = next((o for o in gc.get_objects() if type(o).__name__ == "ScannerManager"), None)
        if scn_mgr is not None:
            out["CandidateRanker"] = {
                "scanner_manager_has_ranker": True,
                "ranker_module": type(getattr(scn_mgr, "ranker", object())).__module__,
                "ranker_class": type(getattr(scn_mgr, "ranker", object())).__name__,
                "ranker_id": id(getattr(scn_mgr, "ranker", None)),
                "ranker_live_state_snapshot": None,
            }
    except Exception:
        logger.exception("P3-1: suppressed exception in runtime_pipeline_diagnostic.py:567 function=<module>")

    # For others: try import modules and note __file__
    for label, (mod_name, _cls) in node_names.items():
        try:
            mod = importlib.import_module(mod_name)
            out[label] = {
                "module": mod_name,
                "module__file__": _module_abs_file(mod),
                "live_object_discovery": "Not reliably available without assumptions",
            }
        except Exception as e:
            out[label] = {"module": mod_name, "error": str(e)}

    return out


# ------------------------------
# Event bus subscribers
# ------------------------------

def collect_event_bus() -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    # backend_v2.core.event_bus has an event_bus object.
    try:
        mod = importlib.import_module("backend_v2.core.event_bus")
        bus = getattr(mod, "event_bus", None)
    except Exception as e:
        return {"error": str(e)}

    out["event_bus_exists"] = bus is not None
    if bus is None:
        return out

    # Dump subscribers. Expect bus.subscribers or similar.
    subs = getattr(bus, "subscribers", None)
    out["subscribers_raw_type"] = str(type(subs))
    out["subscribers"] = None

    if isinstance(subs, dict):
        # keys -> event_name; values -> list of subscribers
        # We'll record counts and callable details if present.
        events_dump = {}
        for event_name, handlers in subs.items():
            try:
                handlers_list = handlers
                # normalize to list
                if not isinstance(handlers_list, list):
                    handlers_list = list(handlers_list) if hasattr(handlers_list, "__iter__") else [handlers_list]
                subscribers = []
                for h in handlers_list:
                    subscribers.append({
                        "subscriber_repr": _safe_repr(h, 400),
                        "subscriber_module": getattr(getattr(h, "__self__", None), "__module__", None),
                        "subscriber_class": getattr(getattr(h, "__self__", None), "__class__", None).__name__ if getattr(h, "__self__", None) else None,
                        "subscriber_method": getattr(h, "__name__", None),
                    })
                events_dump[event_name] = {
                    "subscriber_count": len(subscribers),
                    "subscribers": subscribers,
                }
            except Exception:
                continue
        out["subscribers"] = events_dump
    else:
        # try other attributes
        for attr in ("subscribers", "_subscribers", "handlers", "_handlers"):
            v = getattr(bus, attr, None)
            if isinstance(v, dict):
                out["subscribers"] = {"attr": attr, "keys": list(v.keys())}
                break

    # specific events
    events = [
        "FEATURE_VECTOR_UPDATED_EVENT",
        "SCANNER_CANDIDATE_EVENT",
        "PROBABILITY_EVENT",
        "BRAIN_EVENT",
        "SIGNAL_EVENT",
        "SHADOW_EVENT",
        "EXECUTION_EVENT",
    ]
    out["events_probe"] = {}
    if isinstance(out.get("subscribers"), dict):
        for ev in events:
            out["events_probe"][ev] = out["subscribers"].get(ev)

    out["event_bus_module__file__"] = getattr(mod, "__file__", None)
    out["event_bus_id"] = id(bus)

    return out


# ------------------------------
# Threads / schedulers
# ------------------------------

def collect_threads() -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    try:
        import threading as th

        frames = sys._current_frames()
        threads_data = []
        for t in th.enumerate():
            tid = t.ident
            frame = frames.get(tid)
            stack = []
            if frame is not None:
                stack = traceback.format_stack(frame)
            threads_data.append({
                "name": t.name,
                "target": _safe_repr(getattr(t, "_target", None), 800),
                "daemon": t.daemon,
                "alive": t.is_alive(),
                "ident": t.ident,
                "stack_trace": stack,
            })
        out["thread_count"] = len(threads_data)
        out["threads"] = threads_data
    except Exception as e:
        out["error"] = str(e)
    return out


def collect_schedulers() -> Dict[str, Any]:
    # APScheduler best-effort: look for scheduler instances in GC.
    out: Dict[str, Any] = {"note": "Only detected live scheduler instances via in-memory scanning."}
    found = []

    for o in gc.get_objects():
        try:
            cls_name = type(o).__name__.lower()
            if "scheduler" in cls_name or type(o).__module__.startswith("apscheduler"):
                found.append({"id": id(o), "class": type(o).__name__, "module": type(o).__module__})
        except Exception:
            continue

    out["detected_scheduler_objects"] = found[:50]

    # If we find a scheduler, attempt to dump jobs.
    jobs_dump = []
    for cand in found:
        pass

    # We cannot reliably access candidates by id to call get_jobs() without keeping refs.
    # Instead, attempt import apscheduler scheduler base and scan.
    try:
        from apscheduler.schedulers.base import BaseScheduler  # type: ignore

        schedulers = [o for o in gc.get_objects() if isinstance(o, BaseScheduler)]
        out["apscheduler_instances_count"] = len(schedulers)
        for s in schedulers[:10]:
            try:
                jobs = list(s.get_jobs())
                out_jobs = []
                for j in jobs:
                    out_jobs.append({
                        "id": j.id,
                        "func": _safe_repr(j.func_ref, 400),
                        "trigger": _safe_repr(j.trigger, 400),
                        "next_run_time": _safe_repr(j.next_run_time, 400),
                        "next_run_time_utc": _safe_repr(j.next_run_time, 400),
                        "name": getattr(j, "name", None),
                        "state": None,
                    })
                jobs_dump.append({"scheduler_id": id(s), "scheduler_class": type(s).__name__, "jobs": out_jobs})
            except Exception as e:
                jobs_dump.append({"scheduler_id": id(s), "error": str(e)})
    except Exception:
        # APScheduler not installed or no instances
        out["apscheduler_instances_count"] = 0

    out["jobs_dump"] = jobs_dump
    return out


# ------------------------------
# Database inspection
# ------------------------------

def collect_database() -> Dict[str, Any]:
    # backend_v2 storage: inspect sqlite file if present
    out: Dict[str, Any] = {}
    # Try common paths
    candidate_paths = [
        WORKSPACE_ROOT / "storage" / "predictions.db",
        WORKSPACE_ROOT / "archive" / "backend_legacy" / "storage" / "predictions.db",
        WORKSPACE_ROOT / "archive" / "backend_legacy" / "storage" / "predictions.sqlite3",
        WORKSPACE_ROOT / "archive" / "backend_legacy" / "storage" / "predictions.db",
        WORKSPACE_ROOT / "backend_v2" / "storage" / "predictions.db",
    ]
    db_path = None
    for p in candidate_paths:
        if p.exists() and p.is_file():
            db_path = p
            break
    if db_path is None:
        out["error"] = "No known predictions DB file found in common locations"
        out["checked_paths"] = [str(p) for p in candidate_paths]
        return out

    out["db_path"] = str(db_path)
    out["db_meta"] = _file_meta(db_path)

    try:
        import sqlite3

        conn = sqlite3.connect(str(db_path))
        cur = conn.cursor()
        cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [r[0] for r in cur.fetchall()]
        out["tables"] = tables

        def try_last_row(table: str) -> Any:
            try:
                # best effort: pick a timestamp column if any
                cols = []
                cur.execute(f"PRAGMA table_info({table})")
                cols = [r[1] for r in cur.fetchall()]
                ts_cols = [c for c in cols if "time" in c.lower() or "created" in c.lower() or "timestamp" in c.lower()]
                if ts_cols:
                    ts = ts_cols[0]
                    cur.execute(f"SELECT * FROM {table} ORDER BY {ts} DESC LIMIT 1")
                else:
                    cur.execute(f"SELECT * FROM {table} LIMIT 1")
                row = cur.fetchone()
                if row is None:
                    return None
                # map col names
                if cols:
                    return {c: row[i] for i, c in enumerate(cols) if i < len(row)}
                return row
            except Exception:
                return None

        # attempt common tables for latest values
        # We don't know exact schema; use best-effort matching.
        wanted = [
            "shadow_prediction",
            "shadows",
            "latest_shadow_prediction",
            "signal",
            "signals",
            "execution",
            "learning_record",
            "outcome",
            "prediction_lifecycle",
        ]

        latest: Dict[str, Any] = {}
        for t in tables:
            tl = t.lower()
            if any(w in tl for w in wanted):
                latest[t] = try_last_row(t)

        out["latest_rows_best_effort"] = latest
        conn.close()
    except Exception as e:
        out["error"] = str(e)

    return out


# ------------------------------
# Final decision tree
# ------------------------------

def collect_final_decision_tree() -> Dict[str, Any]:
    # Spec wants PASS/FAIL with reasons/values at each node for ONE candidate.
    # Without re-executing pipeline or code instrumentation, we can only provide
    # the layer5 decision tree already captured in ScannerManager.

    scn_mgr_matches = _try_find_singleton("ScannerManager")
    scanner_manager_obj = None
    if scn_mgr_matches.get("matches"):
        scanner_manager_obj = next((o for o in gc.get_objects() if type(o).__name__ == "ScannerManager"), None)

    out: Dict[str, Any] = {
        "symbol": None,
        "candidate_key": None,
        "tree": [],
        "note": "Only nodes with stored trace evidence are included. Other nodes are omitted if no runtime trace evidence exists.",
    }

    if scanner_manager_obj is None:
        return out

    try:
        out["symbol"] = getattr(scanner_manager_obj, "_last_symbol_received", None)
        dt = getattr(scanner_manager_obj, "_last_decision_tree", None) or []
        out["tree"] = []
        for node in dt:
            out["tree"].append({
                "stage": node.get("stage"),
                "pass": node.get("passed"),
                "reason": node.get("reason"),
                "condition": node.get("condition"),
                "values": node.get("values"),
            })
    except Exception:
        logger.exception("P3-1: suppressed exception in runtime_pipeline_diagnostic.py:868 function=<module>")

    return out


# ------------------------------
# Orchestrator
# ------------------------------

def build_report() -> Dict[str, Any]:
    report: Dict[str, Any] = {
        "generated_at": _now_iso(),
        "script": "backend_v2/tools/runtime_pipeline_diagnostic.py",
        "cwd": os.getcwd(),
        "runtime": {},
    }

    sections: List[Tuple[str, Any]] = []

    sections.append(("SECTION_1_SYSTEM_INFORMATION", collect_system_information()))
    sections.append(("SECTION_2_BUILD_IDENTIFICATION", collect_build_identification()))
    sections.append(("SECTION_3_LAYER_PIPELINE", collect_layer_pipeline_trace()))
    sections.append(("SECTION_4_FEATURE_VECTOR", collect_feature_vector()))
    sections.append(("SECTION_5_SCANNER_OUTPUT", collect_scanner_output()))
    sections.append(("SECTION_6_SCANNER_ENHANCER", collect_scanner_enhancer()))
    sections.append(("SECTION_7_CANDIDATE_LIFECYCLE", collect_candidate_lifecycle()))
    sections.append(("SECTION_8_RANKER", {"note": "Ranker details are included under SECTION_11/remaining nodes best-effort."}))
    sections.append(("SECTION_9_PROBABILITY_ENGINE", {"note": "No live evidence without runtime objects discovery; see SECTION_12 remaining nodes."}))
    sections.append(("SECTION_10_BRAIN_ENGINE", {"note": "No live evidence without runtime objects discovery; see SECTION_12 remaining nodes."}))
    sections.append(("SECTION_11_SIGNAL_GENERATOR", {"note": "No live evidence without runtime objects discovery; see SECTION_12 remaining nodes."}))
    sections.append(("SECTION_12_SHADOW_PREDICTION", {"note": "No live evidence without runtime objects discovery; see database section."}))
    sections.append(("SECTION_13_EVENT_BUS", collect_event_bus()))
    sections.append(("SECTION_14_THREADS", collect_threads()))
    sections.append(("SECTION_15_SCHEDULERS", collect_schedulers()))
    sections.append(("SECTION_16_DATABASE", collect_database()))
    sections.append(("SECTION_17_FINAL_DECISION_TREE", collect_final_decision_tree()))

    report["sections"] = [{name: data} for name, data in sections]

    return report


def write_reports(report: Dict[str, Any]) -> None:
    # TXT: structured plaintext with section headers
    lines: List[str] = []
    lines.append("RUNTIME PIPELINE DIAGNOSTIC REPORT")
    lines.append(f"generated_at (utc): {report.get('generated_at')}")
    lines.append(f"script: {report.get('script')}")
    lines.append("")

    for section in report.get("sections", []):
        for name, data in section.items():
            lines.append("=" * 90)
            lines.append(name)
            lines.append("=" * 90)
            try:
                lines.append(json.dumps(data, indent=2, default=str))
            except Exception:
                lines.append(_safe_repr(data))
            lines.append("")

    REPORT_TXT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    REPORT_JSON.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")


def main() -> None:
    start = time.perf_counter()
    report = build_report()
    report["runtime"]["duration_seconds"] = round(time.perf_counter() - start, 6)

    write_reports(report)

    # Also print paths
    print(f"Report TXT : {REPORT_TXT}")
    print(f"Report JSON: {REPORT_JSON}")


if __name__ == "__main__":
    main()

