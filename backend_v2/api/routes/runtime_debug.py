from __future__ import annotations

import gc
import hashlib
import inspect
import os
import platform
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Callable

from fastapi import APIRouter, Request

from backend_v2.core import dependencies as deps
from backend_v2.core.engine_trace import engine_trace_recorder
from backend_v2.core.runtime_observability import event_bus_snapshot, service_registry_snapshot
from backend_v2.services.opportunities_service import opportunities_service
from backend_v2.services.portfolio_service import portfolio_service
from backend_v2.market_intelligence.composite_runtime import composite_runtime
from backend_v2.market_intelligence.sector_rotation_runtime import sector_rotation_runtime


router = APIRouter()


# ------------------------------
# Constants
# ------------------------------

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


ENGINE_CLASS_SIMPLE_NAMES = {
    "ScannerManager",
    "ScannerEnhancer",
    "CandidateRanker",
    "ProbabilityEngine",
    "BrainEngine",
    "SignalGenerator",
    "ExecutionEngine",
}


PIPELINE_ATTRS = {
    "enhancer",
    "ranker",
    "probability_engine",
    "brain_engine",
    "signal_generator",
    "execution_engine",
    "event_bus",
    "scheduler",
    "storage",
    "publisher",
}


RUNTIME_SEARCH_KEYWORDS = [
    "filtered",
    "hard_reject",
    "execution_metrics",
    "_should_filter_candidate",
    "enhance_candidate",
    "handle_feature_vector",
    "continue",
    "append",
    "publish",
    "event_bus",
    "candidate",
]


TARGET_METHODS = [
    ("ScannerManager", "handle_feature_vector"),
    ("ScannerEnhancer", "enhance_candidate"),
    ("ScannerEnhancer", "_should_filter_candidate"),
    ("ProbabilityEngine", "predict"),
    ("BrainEngine", "score"),
    ("SignalGenerator", "generate"),
    ("ExecutionEngine", "execute"),
]

# ------------------------------
# Small utilities (read-only)
# ------------------------------

def _sha256_text(text: str | bytes | None) -> str | None:
    if text is None:
        return None
    try:
        h = hashlib.sha256()
        if isinstance(text, str):
            data = text.encode("utf-8", errors="replace")
        else:
            data = text
        h.update(data)
        return h.hexdigest()
    except Exception:
        return None


def _sha256_file(path: str | None) -> str | None:
    if not path:
        return None
    try:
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


def _last_modified_epoch(path: str | None) -> float | None:
    if not path:
        return None
    try:
        st = Path(path).stat()
        return float(st.st_mtime)
    except Exception:
        return None


def _safe_file_stat(path: str | None) -> dict[str, Any]:
    if not path:
        return {"exists": False}
    try:
        p = Path(path)
        if not p.exists() or not p.is_file():
            return {"exists": False}
        st = p.stat()
        size_bytes = getattr(st, "st_size", None)
        sha256 = _sha256_file(path)
        md5 = None
        # MD5 requirement for SECTION 12
        try:
            import hashlib as _hashlib

            h = _hashlib.md5()
            with p.open("rb") as f:
                for chunk in iter(lambda: f.read(1024 * 1024), b""):
                    h.update(chunk)
            md5 = h.hexdigest()
        except Exception:
            md5 = None

        inode = getattr(st, "st_ino", None)
        return {
            "exists": True,
            "size_bytes": size_bytes,
            "last_modified_epoch": float(getattr(st, "st_mtime", 0.0)) if hasattr(st, "st_mtime") else None,
            "sha256": sha256,
            "md5": md5,
            "inode": inode,
        }
    except Exception:
        return {"exists": False}


def _module_repr(mod: ModuleType) -> str | None:
    try:
        return repr(mod)
    except Exception:
        return None


def _inspect_module_from_sys(mod_name: str) -> dict[str, Any]:
    if mod_name not in sys.modules:
        return {"loaded": False}
    mod = sys.modules.get(mod_name)
    if mod is None:
        return {"loaded": False}

    file_ = getattr(mod, "__file__", None)
    cached = getattr(mod, "__cached__", None)
    package = getattr(mod, "__package__", None)
    loader = repr(getattr(mod, "__loader__", None)) if getattr(mod, "__loader__", None) is not None else None
    spec = getattr(mod, "__spec__", None)
    spec_dict: dict[str, Any] | None = None
    try:
        spec_dict = {
            "name": getattr(spec, "name", None),
            "origin": getattr(spec, "origin", None),
            "loader": repr(getattr(spec, "loader", None)),
            "has_submodule_search_locations": hasattr(spec, "submodule_search_locations"),
        }
    except Exception:
        spec_dict = None

    return {
        "loaded": True,
        "__file__": file_,
        "__cached__": cached,
        "__package__": package,
        "__loader__": loader,
        "__spec__": spec_dict,
        "id": id(mod),
        "sha256": _sha256_file(file_),
        "last_modified": _last_modified_epoch(file_),
        "module_repr": _module_repr(mod),
    }


def _iter_live_engine_instances() -> list[Any]:
    wanted = []
    try:
        for o in gc.get_objects():
            try:
                cls = o.__class__
                if cls.__name__ in ENGINE_CLASS_SIMPLE_NAMES:
                    wanted.append(o)
            except Exception:
                continue
    except Exception:
        return []
    return wanted


def _safe_public_attrs(obj: Any) -> dict[str, Any]:
    out: dict[str, Any] = {}
    try:
        d = vars(obj) if hasattr(obj, "__dict__") else {}
    except Exception:
        d = {}

    keys = list(d.keys())
    # public attrs only: do not include _private
    for k in keys:
        if not isinstance(k, str):
            continue
        if k.startswith("_"):
            continue
        try:
            v = d.get(k)
            out[k] = {
                "id": id(v) if isinstance(v, object) else None,
                "type": type(v).__name__,
            }
        except Exception:
            out[k] = {"error": True}
    return out

def _safe_ref_counts(obj: Any) -> dict[str, Any]:
    try:
        refs = gc.get_referrers(obj)
        rets = gc.get_referents(obj)
        return {"referrers_count": len(refs), "referents_count": len(rets)}
    except Exception:
        return {"referrers_count": None, "referents_count": None}


def _get_module_file_for_obj(obj: Any) -> str | None:
    try:
        mod = inspect.getmodule(obj.__class__)
        if mod is None:
            return None
        return getattr(mod, "__file__", None)
    except Exception:
        return None


def _inspect_live_instance(obj: Any) -> dict[str, Any]:
    cls = obj.__class__
    file_ = _get_module_file_for_obj(obj)
    return {
        "id": id(obj),
        "class": f"{cls.__module__}.{cls.__qualname__}",
        "module": cls.__module__,
        "file": file_,
        "sha256": _sha256_file(file_),
        "public_attributes": _safe_public_attrs(obj),
        "attribute_ids": {k: v.get("id") for k, v in _safe_public_attrs(obj).items()},
        **_safe_ref_counts(obj),
    }


def _find_class_instances_by_module_simple_name(simple_name: str, module_prefix: str = "backend_v2") -> list[Any]:
    out = []
    for o in _iter_live_engine_instances():
        try:
            if o.__class__.__name__ != simple_name:
                continue
            if not str(o.__class__.__module__).startswith(module_prefix):
                continue
            out.append(o)
        except Exception:
            continue
    return out


def _pipeline_tree_for_manager(manager: Any) -> dict[str, Any]:
    def _node(name: str, attr: str | None) -> dict[str, Any]:
        child = None
        if attr is not None:
            child = getattr(manager, attr, None) if name == "ScannerManager" else None
        return {"attribute": name}

    def _describe_obj(o: Any) -> dict[str, Any]:
        cls = o.__class__
        return {
            "id": id(o),
            "type": f"{cls.__module__}.{cls.__qualname__}",
            "file": getattr(sys.modules.get(cls.__module__), "__file__", None) if cls.__module__ in sys.modules else None,
            "sha256": None,
        }

    root: dict[str, Any] = {"ScannerManager": {}}
    # Direct attrs (SECTION 5 requirements)
    smap = root["ScannerManager"]
    for attr_name in PIPELINE_ATTRS:
        v = None
        try:
            v = getattr(manager, attr_name, None)
        except Exception:
            v = None
        if v is None:
            continue
        cls = v.__class__
        f = getattr(sys.modules.get(cls.__module__), "__file__", None) if cls.__module__ in sys.modules else None
        smap[attr_name] = {
            "attribute": attr_name,
            "type": cls.__name__,
            "id": id(v),
            "module": cls.__module__,
            "file": f,
        }

    # Build nested enhancer->probability/brain/signal->execution when present.
    enhancer = getattr(manager, "enhancer", None) if hasattr(manager, "enhancer") else None
    if enhancer is not None:
        enh_cls = enhancer.__class__
        enh_file = getattr(sys.modules.get(enh_cls.__module__), "__file__", None) if enh_cls.__module__ in sys.modules else None
        enh_node: dict[str, Any] = {
            "ScannerEnhancer": {
                "attribute": "enhancer",
                "id": id(enhancer),
                "module": enh_cls.__module__,
                "file": enh_file,
                "probability_engine": None,
                "brain_engine": None,
                "signal_generator": None,
                "execution_engine": None,
                "children": {},
            }
        }
        # Map attributes on enhancer
        for a in ("probability_engine", "brain_engine", "signal_generator"):
            try:
                cv = getattr(enhancer, a, None)
            except Exception:
                cv = None
            if cv is None:
                continue
            ccls = cv.__class__
            cfile = getattr(sys.modules.get(ccls.__module__), "__file__", None) if ccls.__module__ in sys.modules else None
            enh_node["ScannerEnhancer"]["children"][a] = {
                "attribute": a,
                "type": ccls.__name__,
                "id": id(cv),
                "module": ccls.__module__,
                "file": cfile,
            }

        # If signal_generator has execution_engine
        try:
            sg = getattr(enhancer, "signal_generator", None)
        except Exception:
            sg = None
        if sg is not None:
            sgcls = sg.__class__
            sgfile = getattr(sys.modules.get(sgcls.__module__), "__file__", None) if sgcls.__module__ in sys.modules else None
            enh_node["ScannerEnhancer"]["signal_generator"] = {
                "attribute": "signal_generator",
                "type": sgcls.__name__,
                "id": id(sg),
                "module": sgcls.__module__,
                "file": sgfile,
            }
            try:
                exec_obj = getattr(sg, "execution_engine", None)
            except Exception:
                exec_obj = None
            if exec_obj is not None:
                ecls = exec_obj.__class__
                efile = getattr(sys.modules.get(ecls.__module__), "__file__", None) if ecls.__module__ in sys.modules else None
                enh_node["ScannerEnhancer"]["execution_engine"] = {
                    "attribute": "execution_engine",
                    "type": ecls.__name__,
                    "id": id(exec_obj),
                    "module": ecls.__module__,
                    "file": efile,
                }

        # Attach to root
        smap["enhancer"] = {"ScannerEnhancer": enh_node["ScannerEnhancer"]}

    return root


def _source_dump_for_method(obj_or_cls: Any, method_name: str) -> dict[str, Any]:
    method = None
    try:
        method = getattr(obj_or_cls, method_name)
    except Exception:
        method = None

    if method is None:
        return {"loaded": False}

    try:
        unwrapped = inspect.unwrap(method)
    except Exception:
        unwrapped = method

    try:
        src = inspect.getsource(unwrapped)
    except Exception:
        src = None

    try:
        src_file = inspect.getfile(unwrapped)
    except Exception:
        src_file = inspect.getsourcefile(unwrapped) if hasattr(inspect, "getsourcefile") else None

    try:
        sig = None
        try:
            sig = str(inspect.signature(unwrapped))
        except Exception:
            sig = None
        code = getattr(unwrapped, "__code__", None)
        if code is not None:
            co_filename = getattr(code, "co_filename", None)
            co_firstlineno = getattr(code, "co_firstlineno", None)
            func_id = id(unwrapped)
        else:
            co_filename = None
            co_firstlineno = None
            func_id = id(unwrapped)

        return {
            "loaded": True,
            "method": method_name,
            "signature": sig,
            "function_id": func_id,
            "code_object_id": id(getattr(unwrapped, "__code__", None)) if hasattr(unwrapped, "__code__") else None,
            "co_filename": co_filename,
            "co_firstlineno": co_firstlineno,
            "source_file": src_file,
            "complete_source": src,
            "sha256(source_file)": _sha256_file(src_file),
            "sha256(source)": _sha256_text(src),
        }
    except Exception:
        return {"loaded": False}


def _method_monkey_patch_detection(obj_or_cls: Any, method_name: str) -> dict[str, Any]:
    try:
        method = getattr(obj_or_cls, method_name)
    except Exception:
        return {"method": method_name, "loaded": False}

    try:
        function_id = id(method)
        code_obj = getattr(method, "__code__", None)
        code_id = id(code_obj) if code_obj is not None else None
        co_filename = getattr(code_obj, "co_filename", None) if code_obj is not None else None
        co_firstlineno = getattr(code_obj, "co_firstlineno", None) if code_obj is not None else None

        wrapped = False
        try:
            unwrapped = inspect.unwrap(method)
            wrapped = unwrapped is not method
        except Exception:
            wrapped = False

        defaults = getattr(method, "__defaults__", None)
        closure = getattr(method, "__closure__", None)

        return {
            "method_id": id(method),
            "function_id": function_id,
            "code_object_id": code_id,
            "co_filename": co_filename,
            "co_firstlineno": co_firstlineno,
            "closure": closure,
            "defaults": defaults,
            "wrapped": bool(wrapped),
            "decorated": bool(wrapped),
        }
    except Exception:
        return {"method": method_name, "loaded": False}


def _runtime_search_in_loaded_backend_modules() -> list[dict[str, Any]]:
    matches: list[dict[str, Any]] = []

    for mod_name, mod in list(sys.modules.items()):
        if not isinstance(mod, ModuleType):
            continue
        if not mod_name.startswith("backend_v2"):
            continue
        try:
            src = inspect.getsource(mod)
        except Exception:
            continue
        filename = getattr(mod, "__file__", None)
        try:
            lines = src.splitlines()
        except Exception:
            continue
        for i, line in enumerate(lines, start=1):
            for kw in RUNTIME_SEARCH_KEYWORDS:
                if kw in line:
                    matches.append(
                        {
                            "module": mod_name,
                            "filename": filename,
                            "line": i,
                            "matching_line": line[:2000],
                        }
                    )
                    break
    return matches


def _build_candidate_pipeline_from_instances() -> list[dict[str, Any]]:
    # SECTION 9: build actual runtime execution chain using discovered instances.
    # We report a list of chains (one per discovered execution pipeline root).
    chains: list[dict[str, Any]] = []

    managers = _find_class_instances_by_module_simple_name("ScannerManager")
    for mgr in managers:
        chain: dict[str, Any] = {
            "object_id": id(mgr),
            "ScannerManager": {
                "object_id": id(mgr),
                "method_id": id(getattr(mgr, "handle_feature_vector", None)) if hasattr(mgr, "handle_feature_vector") else None,
                "module": type(mgr).__module__,
                "filename": getattr(sys.modules.get(type(mgr).__module__), "__file__", None),
            },
        }

        enhancer = getattr(mgr, "enhancer", None)
        if enhancer is not None:
            chain["ScannerEnhancer"] = {
                "object_id": id(enhancer),
                "method_id": id(getattr(enhancer, "enhance_candidate", None)) if hasattr(enhancer, "enhance_candidate") else None,
                "module": type(enhancer).__module__,
                "filename": getattr(sys.modules.get(type(enhancer).__module__), "__file__", None),
            }

            ranker = getattr(mgr, "ranker", None)
            if ranker is not None:
                chain["CandidateRanker"] = {
                    "object_id": id(ranker),
                    "method_id": id(getattr(ranker, "rank", None)) if hasattr(ranker, "rank") else None,
                    "module": type(ranker).__module__,
                    "filename": getattr(sys.modules.get(type(ranker).__module__), "__file__", None),
                }

            prob = getattr(enhancer, "probability_engine", None)
            if prob is not None:
                chain["ProbabilityEngine"] = {
                    "object_id": id(prob),
                    "method_id": id(getattr(prob, "predict", None)) if hasattr(prob, "predict") else None,
                    "module": type(prob).__module__,
                    "filename": getattr(sys.modules.get(type(prob).__module__), "__file__", None),
                }

            brain = getattr(enhancer, "brain_engine", None)
            if brain is not None:
                chain["BrainEngine"] = {
                    "object_id": id(brain),
                    "method_id": id(getattr(brain, "score", None)) if hasattr(brain, "score") else None,
                    "module": type(brain).__module__,
                    "filename": getattr(sys.modules.get(type(brain).__module__), "__file__", None),
                }

            sig = getattr(enhancer, "signal_generator", None)
            if sig is not None:
                chain["SignalGenerator"] = {
                    "object_id": id(sig),
                    "method_id": id(getattr(sig, "generate", None)) if hasattr(sig, "generate") else None,
                    "module": type(sig).__module__,
                    "filename": getattr(sys.modules.get(type(sig).__module__), "__file__", None),
                }

                exec_obj = getattr(sig, "execution_engine", None)
                if exec_obj is not None:
                    chain["ExecutionEngine"] = {
                        "object_id": id(exec_obj),
                        "method_id": id(getattr(exec_obj, "execute", None)) if hasattr(exec_obj, "execute") else None,
                        "module": type(exec_obj).__module__,
                        "filename": getattr(sys.modules.get(type(exec_obj).__module__), "__file__", None),
                    }

        chains.append(chain)

    return chains


def _runtime_event_bus_snapshot() -> dict[str, Any]:
    # SECTION 10: discover event bus + publisher/subscriber/callbacks via live objects.
    out: dict[str, Any] = {
        "event_bus_objects": [],
    }

    try:
        for o in gc.get_objects():
            try:
                name = type(o).__name__.lower()
                if not any(k in name for k in ("bus", "event_bus", "publisher", "dispatcher")):
                    continue
                # Heuristic: has publish/subscribe-like callables
                publish = getattr(o, "publish", None)
                subscribe = getattr(o, "subscribe", None)
                if not callable(publish) and not callable(subscribe):
                    continue

                bus_entry: dict[str, Any] = {
                    "id": id(o),
                    "type": f"{type(o).__module__}.{type(o).__qualname__}",
                    "file": _get_module_file_for_obj(o),
                    "publish": None,
                    "subscribers": [],
                }

                # Try to find internal subscriber registries without mutating
                reg_candidates = []
                for attr in ("subscribers", "_subscribers", "callbacks", "_callbacks", "registry", "_registry", "handlers", "_handlers"):
                    try:
                        v = getattr(o, attr, None)
                    except Exception:
                        continue
                    if isinstance(v, dict):
                        reg_candidates.append((attr, v))

                for attr, v in reg_candidates[:5]:
                    # v: event_name -> list/callbacks
                    for event_name, handlers in list(v.items())[:2000]:
                        # normalize handlers to iterable
                        try:
                            if isinstance(handlers, (list, tuple, set)):
                                handler_list = list(handlers)
                            else:
                                handler_list = [handlers]
                        except Exception:
                            handler_list = []

                        for cb in handler_list[:2000]:
                            try:
                                cb_file = inspect.getsourcefile(cb) if callable(cb) else None
                            except Exception:
                                cb_file = None
                            cb_src = None
                            cb_sha = None
                            try:
                                if callable(cb):
                                    cb_src = inspect.getsource(cb)
                                    cb_sha = _sha256_text(cb_src)
                            except Exception:
                                cb_src = None
                            bus_entry["subscribers"].append(
                                {
                                    "callback": {
                                        "callback_id": id(cb),
                                        "callback_file": cb_file,
                                        "callback_source_sha256": cb_sha,
                                        "callback_source": cb_src,
                                    },
                                    "event": str(event_name),
                                }
                            )

                out["event_bus_objects"].append(bus_entry)

            except Exception:
                continue
    except Exception:
        pass

    return out


# ------------------------------
# Endpoint
# ------------------------------
def _event_bus_counts_fast() -> dict[str, Any]:
    try:
        snapshot = event_bus_snapshot()
        bus = deps.get_event_bus()
        subscribers = getattr(bus, "subscribers", {})
        subscriber_counts = {
            str(event_name): len(callbacks)
            for event_name, callbacks in getattr(subscribers, "items", lambda: [])()
        }
        return {
            "event_bus_id": id(bus) if bus is not None else snapshot["health"].get("service"),
            "health": snapshot["health"],
            "subscriber_counts": subscriber_counts,
            "diagnostics": snapshot,
        }
    except Exception as exc:
        return {"status": "error", "error": str(exc), "subscriber_counts": {}}


def _service_summary_fast() -> dict[str, Any]:
    snapshot = service_registry_snapshot()
    return {
        name: {
            "available": True,
            "class": row.get("class"),
            "id": row.get("object_id"),
            "running": row.get("running"),
            "initialized": row.get("initialized"),
            "health": row.get("healthy"),
            "last_activity": row.get("last_activity"),
            "dependencies": row.get("dependencies"),
        }
        for name, row in snapshot["services"].items()
    }


def _scanner_candidates_fast() -> list[dict[str, Any]]:
    try:
        scanner_manager = deps.get_scanner_manager()
        if scanner_manager is not None and hasattr(scanner_manager, "get_candidates"):
            return scanner_manager.get_candidates()
    except Exception:
        pass
    return []


@router.get("/debug/runtime")
def runtime_debug(deep: bool = False, include_hashes: bool = False) -> dict[str, Any]:
    # SECTION 1
    fastapi_pid = os.getpid()
    fastapi_host = ""
    try:
        import socket

        fastapi_host = socket.gethostname()
    except Exception:
        fastapi_host = "unknown"

    section1 = {
        "cwd": os.getcwd(),
        "process_id": os.getpid(),
        "thread_id": threading.current_thread().ident,
        "hostname": fastapi_host,
        "python_executable": sys.executable,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "fastapi_pid": fastapi_pid,
        "current_working_directory": os.getcwd(),
    }

    if not deep:
        services = _service_summary_fast()
        return {
            "SECTION_1": section1,
            "SECTION_10": _event_bus_counts_fast(),
            "SECTION_12": {"modules": {}, "hashing": "disabled"},
            "SECTION_13": {
                "services": services,
                "runtime_health": "PASS" if services.get("scanner_manager", {}).get("available") else "FAIL",
            },
            "SECTION_14": {"scanner_candidates": _scanner_candidates_fast()},
            "mode": "fast",
        }

    # SECTION 2
    site_packages = []
    try:
        import site

        site_packages = [p for p in getattr(site, "getsitepackages", lambda: [])()]
        if not site_packages:
            # fallback: sys.path based extraction
            site_packages = [p for p in sys.path if "site-packages" in str(p)]
    except Exception:
        site_packages = []

    current_package_roots: list[str] = []
    try:
        # Derive roots for already-loaded backend_v2 packages via sys.modules
        for name, mod in sys.modules.items():
            if not name.startswith("backend_v2"):
                continue
            mod_file = getattr(mod, "__file__", None)
            if not mod_file:
                continue
            try:
                pkg_root = str(Path(mod_file).resolve().parents[0])
                if pkg_root not in current_package_roots:
                    current_package_roots.append(pkg_root)
            except Exception:
                continue
    except Exception:
        current_package_roots = []

    section2 = {
        "sys_path": list(sys.path),
        "PYTHONPATH": os.environ.get("PYTHONPATH"),
        "sys_meta_path": [repr(x) for x in sys.meta_path],
        "sys_modules_count": len(sys.modules),
        "site-packages": site_packages,
        "current_package_roots": current_package_roots,
    }

    # SECTION 3
    loaded_modules = {}
    for k, mod_name in TARGET_MODULES.items():
        loaded_modules[k] = _inspect_module_from_sys(mod_name)

    section3 = {"modules": loaded_modules}

    # SECTION 4
    live_instances = []
    try:
        for inst in _iter_live_engine_instances():
            cls_name = inst.__class__.__name__
            if cls_name not in ENGINE_CLASS_SIMPLE_NAMES:
                continue
            live_instances.append(_inspect_live_instance(inst))
    except Exception:
        live_instances = []

    section4 = {"instances": live_instances}

    # SECTION 5 + 9: pipeline wiring based on discovered ScannerManager instances
    managers = []
    try:
        managers = _find_class_instances_by_module_simple_name("ScannerManager")
    except Exception:
        managers = []

    section5 = {
        "pipelines": [
            {"scanner_manager": {"id": id(m), "wiring": _pipeline_tree_for_manager(m)}}
            for m in managers
        ]
    }

    # SECTION 6 + 7
    section6 = {"methods": {}}
    section7 = {"methods": {}}

    def _resolve_class_from_sys(module_name: str, cls_simple_name: str) -> Any | None:
        mod = sys.modules.get(module_name)
        if mod is None:
            return None
        for n in dir(mod):
            try:
                a = getattr(mod, n)
            except Exception:
                continue
            if isinstance(a, type) and a.__name__ == cls_simple_name:
                return a
        return None

    CLASS_TO_MODULE = {
        "ScannerManager": "backend_v2.layer5_scanners.scanner_manager",
        "ScannerEnhancer": "backend_v2.layer5_scanners.scanner_enhancer",
        "ProbabilityEngine": "backend_v2.layer6_probability.probability_engine",
        "BrainEngine": "backend_v2.layer7_signals.brain_engine",
        "SignalGenerator": "backend_v2.layer7_signals.signal_generator",
        "ExecutionEngine": "backend_v2.layer9_execution.execution_engine",
    }

    for cls_name, method_name in TARGET_METHODS:
        mod_name = CLASS_TO_MODULE.get(cls_name)
        cls_obj = _resolve_class_from_sys(mod_name, cls_name) if mod_name else None
        key = f"{cls_name}.{method_name}"
        if cls_obj is None:
            section6["methods"][key] = {"loaded": False}
            section7["methods"][key] = {"loaded": False}
            continue

        section6["methods"][key] = _source_dump_for_method(cls_obj, method_name)
        section7["methods"][key] = _method_monkey_patch_detection(cls_obj, method_name)

    # SECTION 8
    section8 = {"matches": _runtime_search_in_loaded_backend_modules()}

    # SECTION 9
    section9 = {"chains": _build_candidate_pipeline_from_instances()}

    # SECTION 10
    section10 = _runtime_event_bus_snapshot()

    # SECTION 11 Duplicate Runtime Detection
    # We'll detect duplicates by module name + class name counts from gc.get_objects and sys.modules.
    duplicates = {
        "duplicate_modules": [],
        "duplicate_classes": [],
        "duplicate_scanner_managers": 0,
        "duplicate_scanner_enhancers": 0,
        "duplicate_candidate_rankers": 0,
        "duplicate_probability_engines": 0,
        "duplicate_brain_engines": 0,
        "duplicate_signal_generators": 0,
        "duplicate_execution_engines": 0,
    }

    try:
        # Modules: duplicates not well-defined in sys.modules, but we can spot alias pairs.
        # We'll report classes duplicated by multiple instances.
        instances = _iter_live_engine_instances()
        by_cls = {}
        for o in instances:
            try:
                cn = o.__class__.__qualname__
                by_cls.setdefault(cn, []).append(o)
            except Exception:
                continue

        for cn, arr in by_cls.items():
            if len(arr) > 1:
                duplicates["duplicate_classes"].append(
                    {"class": cn, "count": len(arr), "ids": [id(x) for x in arr[:50]]}
                )

        # specific duplicates
        def _count(name: str) -> int:
            c = 0
            for o in instances:
                if o.__class__.__name__ == name:
                    c += 1
            return c

        duplicates["duplicate_scanner_managers"] = _count("ScannerManager")
        duplicates["duplicate_scanner_enhancers"] = _count("ScannerEnhancer")
        duplicates["duplicate_candidate_rankers"] = _count("CandidateRanker")
        duplicates["duplicate_probability_engines"] = _count("ProbabilityEngine")
        duplicates["duplicate_brain_engines"] = _count("BrainEngine")
        duplicates["duplicate_signal_generators"] = _count("SignalGenerator")
        duplicates["duplicate_execution_engines"] = _count("ExecutionEngine")

    except Exception:
        pass

    section11 = duplicates

    # SECTION 12 Hash Verification
    mod_hashes: dict[str, Any] = {}
    if include_hashes:
        for name, mod in list(sys.modules.items()):
            if not isinstance(mod, ModuleType):
                continue
            file_ = getattr(mod, "__file__", None)
            if not file_:
                continue
            # Only verify files that exist and are files.
            meta = _safe_file_stat(file_)
            mod_hashes[name] = {
                "sha256": meta.get("sha256"),
                "md5": meta.get("md5"),
                "last_modified": meta.get("last_modified_epoch"),
                "size": meta.get("size_bytes"),
                "inode": meta.get("inode"),
            }

    section12 = {"modules": mod_hashes, "hashing": "enabled" if include_hashes else "disabled"}

    # SECTION 13 Summary
    summary = {
        "scanner_manager_instances": len(managers),
        "scanner_enhancer_instances": sum(1 for o in _iter_live_engine_instances() if o.__class__.__name__ == "ScannerEnhancer"),
        "candidate_ranker_instances": sum(1 for o in _iter_live_engine_instances() if o.__class__.__name__ == "CandidateRanker"),
        "probability_engine_instances": sum(1 for o in _iter_live_engine_instances() if o.__class__.__name__ == "ProbabilityEngine"),
        "brain_engine_instances": sum(1 for o in _iter_live_engine_instances() if o.__class__.__name__ == "BrainEngine"),
        "signal_generator_instances": sum(1 for o in _iter_live_engine_instances() if o.__class__.__name__ == "SignalGenerator"),
        "execution_engine_instances": sum(1 for o in _iter_live_engine_instances() if o.__class__.__name__ == "ExecutionEngine"),
        "duplicate_modules": bool(section11.get("duplicate_modules")),
        "duplicate_classes": bool(section11.get("duplicate_classes")),
        "runtime_health": "PASS" if managers else "FAIL",
    }

    # SECTION 13 returned summary. (Fix: section13 variable was referenced but never defined)
    section13 = summary
    try:
        scanner_manager = deps.get_scanner_manager()
        runtime_candidates = scanner_manager.get_candidates() if scanner_manager is not None else []
    except Exception:
        runtime_candidates = []

    section14 = {"scanner_candidates": runtime_candidates}

    return {
        "SECTION_1": section1,
        "SECTION_2": section2,
        "SECTION_3": section3,
        "SECTION_4": section4,
        "SECTION_5": section5,
        "SECTION_6": section6,
        "SECTION_7": section7,
        "SECTION_8": section8,
        "SECTION_9": section9,
        "SECTION_10": section10,
        "SECTION_11": section11,
        "SECTION_12": section12,
        "SECTION_13": section13,
        "SECTION_14": section14,
    }


@router.get("/debug/opportunities-runtime")
def opportunities_runtime_debug() -> dict[str, Any]:
    """Return an Opportunities-page runtime certification snapshot.

    This endpoint exposes the same kind of runtime observability the trading
    cockpit debug pages use, focused on Opportunities projection health,
    market-session state, and recent pipeline lineage.
    """
    try:
        runtime = opportunities_service.get_runtime()
    except Exception as exc:  # pragma: no cover - defensive fallback
        runtime = {"events_seen": 0, "opportunities_cached": 0, "initialized": False, "error": str(exc)}

    service_snapshot = {
        "initialized": runtime.get("initialized", False),
        "events_seen": runtime.get("events_seen", 0),
        "opportunities_cached": runtime.get("opportunities_cached", 0),
        "market_session": runtime.get("market_session", "UNKNOWN"),
        "last_reset_event": runtime.get("last_reset_event", "NONE"),
        "last_updated_at": runtime.get("last_updated_at"),
        "pipeline_states": runtime.get("pipeline_states", {}),
        "trace_ids": runtime.get("trace_ids", []),
        "recent_opportunities": runtime.get("recent_opportunities", []),
    }

    return {
        "service": service_snapshot,
        "pipeline_states": service_snapshot["pipeline_states"],
        "recent_opportunities": service_snapshot["recent_opportunities"],
    }


@router.get("/debug/sector-rotation-runtime")
def sector_rotation_runtime_debug() -> dict[str, Any]:
    """Return the SectorRotationEngine runtime certification snapshot."""
    try:
        runtime = sector_rotation_runtime.get_runtime()
    except Exception as exc:
        runtime = {"initialized": False, "error": str(exc)}
    return runtime


@router.get("/debug/composite-runtime")
def composite_runtime_debug() -> dict[str, Any]:
    """Return the CompositeStrengthEngine runtime certification snapshot."""
    try:
        runtime = composite_runtime.get_runtime()
    except Exception as exc:
        runtime = {"initialized": False, "error": str(exc)}
    return runtime


@router.get("/debug/portfolio-runtime")
def portfolio_runtime_debug() -> dict[str, Any]:
    """Return the Portfolio & Performance page runtime certification snapshot.

    Exposes the same kind of observability the Trading Cockpit and
    Opportunities debug endpoints provide, focused on the Portfolio page
    read-model projection health: EventBus events projected, cached position
    / outcome / summary / risk / equity / capital stores, market-session
    state, and recent pipeline lineage (trace ids).

    Single source of truth: ``portfolio_service.get_runtime()``.
    """
    try:
        runtime = portfolio_service.get_runtime()
    except Exception as exc:  # pragma: no cover - defensive fallback
        runtime = {"events_seen": 0, "positions_cached": 0, "outcomes_cached": 0, "initialized": False, "error": str(exc)}

    service_snapshot = {
        "initialized": runtime.get("initialized", False),
        "events_seen": runtime.get("events_seen", 0),
        "positions_cached": runtime.get("positions_cached", 0),
        "outcomes_cached": runtime.get("outcomes_cached", 0),
        "market_session": runtime.get("market_session", "UNKNOWN"),
        "last_reset_event": runtime.get("last_reset_event", "NONE"),
        "last_updated_at": runtime.get("last_updated_at"),
        "pipeline_states": runtime.get("pipeline_states", {}),
        "trace_ids": runtime.get("trace_ids", []),
    }

    return {
        "service": service_snapshot,
        "pipeline_states": service_snapshot["pipeline_states"],
        "market_session": service_snapshot["market_session"],
        "last_updated_at": service_snapshot["last_updated_at"],
        "trace_ids": service_snapshot["trace_ids"],
    }


@router.get("/debug/engine-trace")
def engine_trace_debug() -> dict[str, Any]:
    """Return passive production trace recorder state."""
    return engine_trace_recorder.snapshot()


@router.get("/api/v2/runtime/services")
def runtime_services() -> dict[str, Any]:
    """Return read-only singleton ServiceRegistry diagnostics."""
    return service_registry_snapshot()


@router.get("/api/v2/runtime/eventbus")
def runtime_eventbus() -> dict[str, Any]:
    """Return read-only EventBus diagnostics."""
    return event_bus_snapshot()


@router.get("/api/v2/runtime/engine-trace")
def runtime_engine_trace() -> dict[str, Any]:
    """Return read-only current engine trace status."""
    return engine_trace_recorder.runtime_status()


@router.get("/debug/production-validation")
def production_validation(request: Request) -> dict[str, Any]:
    """Run the Production Validation Harness against the live runtime.

    Builds a RuntimeContext from the running app's lifecycle manager,
    ServiceRegistry, DependencyContainer, EventBus, and FastAPI app, then
    runs all validators in LIVE mode and regenerates the four validation
    reports.

    This endpoint observes only — it never modifies production logic,
    services, or the EventBus.
    """
    from backend_v2.validation.production_validator import ProductionValidator
    from backend_v2.validation.validation_models import RuntimeContext

    # Resolve live runtime references from app.state
    app = request.app
    lifecycle_manager = getattr(app.state, "lifecycle_manager", None)
    service_registry = None
    dependency_container = None
    event_bus = None
    scheduler = None
    runtime_manager = None
    if lifecycle_manager is not None:
        try:
            service_registry = lifecycle_manager.service_registry
        except Exception:
            pass
        try:
            dependency_container = lifecycle_manager.dependency_container
        except Exception:
            pass
        # Scheduler / runtime manager may live on lifecycle or registry
        try:
            scheduler = lifecycle_manager.scheduler
        except Exception:
            scheduler = None
        try:
            runtime_manager = lifecycle_manager.runtime_manager
        except Exception:
            runtime_manager = None

    # Fallback: resolve scheduler / runtime_manager from app.state
    if scheduler is None:
        try:
            scheduler = app.state.scheduler
        except Exception:
            pass
    if runtime_manager is None:
        try:
            runtime_manager = app.state.runtime_manager
        except Exception:
            pass

    # Fallback: resolve scheduler / runtime_manager from service_registry
    if scheduler is None and service_registry is not None:
        try:
            scheduler = service_registry.get("scheduler")
        except Exception:
            pass
    if runtime_manager is None and service_registry is not None:
        try:
            runtime_manager = service_registry.get("runtime_manager")
        except Exception:
            pass

    # Fallback: resolve scheduler / runtime_manager from dependency_container
    if scheduler is None and dependency_container is not None:
        try:
            scheduler = dependency_container.resolve("scheduler")
        except Exception:
            pass
    if runtime_manager is None and dependency_container is not None:
        try:
            runtime_manager = dependency_container.resolve("runtime_manager")
        except Exception:
            pass

    # Resolve event_bus from service_registry first (authoritative registration)
    if event_bus is None and service_registry is not None:
        try:
            event_bus = service_registry.get("event_bus")
        except Exception:
            pass
    if event_bus is None and dependency_container is not None:
        try:
            event_bus = dependency_container.resolve("event_bus")
        except Exception:
            pass

    # Fallback: resolve via deps helpers
    if event_bus is None:
        try:
            event_bus = deps.get_event_bus()
        except Exception:
            pass

    runtime_context = RuntimeContext(
        mode="LIVE",
        fastapi_app=app,
        lifecycle_manager=lifecycle_manager,
        service_registry=service_registry,
        dependency_container=dependency_container,
        event_bus=event_bus,
        scheduler=scheduler,
        runtime_manager=runtime_manager,
    )

    validator = ProductionValidator(runtime_context=runtime_context)
    report = validator.run_all()

    # Convert report to JSON-serializable dict
    def _result_to_dict(r: Any) -> dict[str, Any]:
        d = {
            k: (v.value if hasattr(v, "value") else v)
            for k, v in vars(r).items()
            if not k.startswith("_")
        }
        return d

    # ── Infrastructure block (read-only runtime references) ──────────────
    infrastructure = {
        "lifecycle_manager": {
            "resolved": lifecycle_manager is not None,
            "type": type(lifecycle_manager).__name__ if lifecycle_manager is not None else None,
        },
        "service_registry": {
            "resolved": service_registry is not None,
            "type": type(service_registry).__name__ if service_registry is not None else None,
        },
        "dependency_container": {
            "resolved": dependency_container is not None,
            "type": type(dependency_container).__name__ if dependency_container is not None else None,
        },
        "event_bus": {
            "resolved": event_bus is not None,
            "type": type(event_bus).__name__ if event_bus is not None else None,
        },
        "scheduler": {
            "resolved": scheduler is not None,
            "type": type(scheduler).__name__ if scheduler is not None else None,
        },
        "runtime_manager": {
            "resolved": runtime_manager is not None,
            "type": type(runtime_manager).__name__ if runtime_manager is not None else None,
        },
    }

    # ── Live EventBus detail (read-only snapshot) ────────────────────────
    # Registered event types, subscriber count, processed/dropped counters,
    # and last-published payload metadata observed from the live EventBus.
    try:
        event_bus_live = event_bus_snapshot()
    except Exception:
        event_bus_live = {"status": "error"}

    return {
        "mode": report.summary.get("mode"),
        "timestamp": report.timestamp,
        "readiness_score": report.readiness_score,
        "readiness_verdict": report.readiness_verdict,
        "summary": report.summary,
        "infrastructure": infrastructure,
        "event_bus_live": event_bus_live,
        "runtime_results": [_result_to_dict(r) for r in report.runtime_results],
        "eventbus_results": [_result_to_dict(r) for r in report.eventbus_results],
        "api_results": [_result_to_dict(r) for r in report.api_results],
        "ownership_results": [_result_to_dict(r) for r in report.ownership_results],
        "trace_results": [_result_to_dict(r) for r in report.trace_results],
        "reports_generated": {
            "runtime": "backend_v2/reports/VALIDATION_RUNTIME_REPORT.md",
            "eventbus": "backend_v2/reports/VALIDATION_EVENTBUS_REPORT.md",
            "api": "backend_v2/reports/VALIDATION_API_REPORT.md",
            "ownership": "backend_v2/reports/VALIDATION_OWNERSHIP_REPORT.md",
            "trace": "backend_v2/reports/VALIDATION_TRACE_REPORT.md",
            "summary": "backend_v2/reports/VALIDATION_SUMMARY.md",
        },
    }

