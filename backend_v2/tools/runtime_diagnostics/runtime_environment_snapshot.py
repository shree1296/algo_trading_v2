"""
Runtime Environment Snapshot for FastAPI application.

Exposes a FastAPI endpoint to dump:
- Runtime identity (cwd, PID, Python executable, version, platform)
- sys.path and PYTHONPATH
- Loaded modules (from sys.modules) with:
  - __file__, __cached__, __package__, __spec__, __loader__
  - SHA256, last modified time
- Count of backend_v2 modules in sys.modules

Usage:
    from backend_v2.tools.runtime_diagnostics.runtime_environment_snapshot import router as env_router
    app.include_router(env_router, prefix="/debug")
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import sys
import time
import threading
from dataclasses import asdict, dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Dict

from fastapi import APIRouter, FastAPI

# Use APIRouter to avoid mounting issues
router = APIRouter(prefix="/environment", tags=["debug"])

# Modules to inspect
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

# Ensure the report path is correct
REPORT_DIR = Path(__file__).resolve().parents[3] / "debug_reports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)
REPORT_PATH = REPORT_DIR / "runtime_environment_snapshot.json"

@dataclass
class ModuleSpecInfo:
    name: str
    imported: bool
    error: str | None
    module_file: str | None
    module_cached: str | None
    module_file_sha256: str | None
    last_modified_epoch: float | None
    module_repr: str | None
    module_spec: Dict[str, Any] | None
    module_loader: str | None

def _sha256_file(path: str | None) -> str | None:
    """Compute SHA256 of a file."""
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
    except Exception as e:
        print(f"Error computing SHA256 for {path}: {e}", file=sys.stderr)
        return None

def _module_spec_to_dict(spec: Any) -> Dict[str, Any] | None:
    """Serialize module spec to a dictionary."""
    if spec is None:
        return None
    try:
        return {
            "name": getattr(spec, "name", None),
            "origin": getattr(spec, "origin", None),
            "loader": repr(getattr(spec, "loader", None)),
            "has_submodule_search_locations": hasattr(spec, "submodule_search_locations"),
            "submodule_search_locations": list(getattr(spec, "submodule_search_locations", []))
        }
    except Exception:
        return {"error": "failed_to_serialize_module_spec"}

def _inspect_module(mod: ModuleType) -> ModuleSpecInfo:
    """Inspect a module and extract metadata."""
    file_ = getattr(mod, "__file__", None)
    cached = getattr(mod, "__cached__", None)
    sha = _sha256_file(file_)
    last_mod = None
    if file_:
        try:
            st = Path(file_).stat()
            last_mod = st.st_mtime
        except Exception:
            last_mod = None
    spec = getattr(mod, "__spec__", None)
    loader = repr(getattr(mod, "__loader__", None))

    return ModuleSpecInfo(
        name=mod.__name__,
        imported=True,
        error=None,
        module_file=file_,
        module_cached=cached,
        module_file_sha256=sha,
        last_modified_epoch=last_mod,
        module_repr=repr(mod),
        module_spec=_module_spec_to_dict(spec),
        module_loader=loader,
    )

@router.get("/")
def get_environment_snapshot():
    """
    Generate a snapshot of the runtime environment.
    This endpoint runs inside the FastAPI process and inspects sys.modules.
    """
    snap: Dict[str, Any] = {
        "generated_at_epoch": time.time(),
        "generated_at_iso": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "runtime_identity": {
            "cwd": os.getcwd(),
            "process_id": os.getpid(),
            "python_executable": sys.executable,
            "python_version": platform.python_version(),
            "platform": platform.platform(),
            "thread_id": threading.current_thread().ident,
        },
        "import_paths": {
            "sys_path": list(sys.path),
            "PYTHONPATH_env": os.environ.get("PYTHONPATH"),
        },
        "env": {
            k: os.environ.get(k)
            for k in ("DEBUG_LAYER5", "FASTAPI_ENV", "ENV", "LOG_LEVEL")
            if k in os.environ
        },
        "importlib_bootstrap": {
            "meta_path": [repr(x) for x in sys.meta_path],
        },
        "loaded_modules_target": {},
        "sys_modules_present": {},
        "backend_modules_count": 0,
        "backend_modules_list": [],
    }

    # Count backend_v2 modules in sys.modules
    backend_modules = [name for name in sys.modules if name.startswith("backend_v2.")]
    snap["backend_modules_count"] = len(backend_modules)
    snap["backend_modules_list"] = backend_modules

    # Inspect target modules
    for key, mod_name in TARGET_MODULES.items():
        if mod_name in sys.modules:
            mod = sys.modules[mod_name]
            info = _inspect_module(mod)
        else:
            info = ModuleSpecInfo(
                name=mod_name,
                imported=False,
                error=f"Module '{mod_name}' not found in sys.modules",
                module_file=None,
                module_cached=None,
                module_file_sha256=None,
                last_modified_epoch=None,
                module_repr=None,
                module_spec=None,
                module_loader=None,
            )
        snap["loaded_modules_target"][key] = asdict(info)
        snap["sys_modules_present"][key] = mod_name in sys.modules

    # Write report
    try:
        with open(REPORT_PATH, "w", encoding="utf-8") as f:
            json.dump(snap, f, indent=2, default=str)
    except Exception as e:
        print(f"Error writing report to {REPORT_PATH}: {e}", file=sys.stderr)
        return {
            "status": "error",
            "error": str(e),
            "report_path": str(REPORT_PATH),
        }

    return {
        "status": "success",
        "report_path": str(REPORT_PATH),
        "backend_modules_count": snap["backend_modules_count"],
        "backend_modules_list": snap["backend_modules_list"],
    }