"""Runtime-only module verification for backend imports.

This script intentionally inspects only the currently running Python runtime:
sys.path, environment import paths, imported modules, loaded module __file__
values, object ids, and hashes of files that Python actually loaded.
"""

from __future__ import annotations

import hashlib
import importlib
import os
import sys
import traceback
from pathlib import Path
from types import ModuleType
from typing import Any


MODULES_TO_VERIFY = [
    "backend_v2.layer4_features.feature_engine",
    "backend_v2.layer5_scanners.scanner_manager",
    "backend_v2.layer5_scanners.scanner_enhancer",
    "backend_v2.layer5_scanners.candidate_ranker",
    "backend_v2.layer6_probability.probability_engine",
    "backend_v2.layer7_signals.brain_engine",
    "backend_v2.layer7_signals.signal_generator",
    "backend_v2.layer9_execution.execution_engine",
]

ROOT_IMPORTS = ["backend_v2", "backend"]
REPORT_PATH = (
    Path(__file__).resolve().parents[1]
    / "debug_reports"
    / "runtime_module_verification.txt"
)


def _line(buffer: list[str], text: str = "") -> None:
    print(text)
    buffer.append(text)


def _format_header(buffer: list[str], title: str) -> None:
    _line(buffer)
    _line(buffer, "=" * 80)
    _line(buffer, title)
    _line(buffer, "=" * 80)


def _module_file(module: ModuleType | None) -> str | None:
    if module is None:
        return None
    value = getattr(module, "__file__", None)
    if value is None:
        return None
    return str(value)


def _sha256_loaded_file(module: ModuleType | None) -> tuple[str | None, str | None]:
    loaded_file = _module_file(module)
    if not loaded_file:
        return None, "module has no __file__"

    path = Path(loaded_file)
    try:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
    except Exception:
        return None, traceback.format_exc()
    return digest, None


def _try_import(name: str) -> tuple[ModuleType | None, str | None]:
    try:
        return importlib.import_module(name), None
    except Exception:
        return None, traceback.format_exc()


def _status(ok: bool) -> str:
    return "PASS" if ok else "FAIL"


def _is_backend_module(name: str) -> bool:
    return name == "backend" or name.startswith("backend.") or name == "backend_v2" or name.startswith("backend_v2.")


def _loaded_backend_modules() -> list[tuple[str, str | None]]:
    loaded: list[tuple[str, str | None]] = []
    for name, module in sorted(sys.modules.items()):
        if _is_backend_module(name):
            loaded.append((name, _module_file(module)))
    return loaded


def _duplicate_files(loaded: list[tuple[str, str | None]]) -> dict[str, list[str]]:
    by_file: dict[str, list[str]] = {}
    for name, loaded_file in loaded:
        if loaded_file:
            by_file.setdefault(str(Path(loaded_file).resolve()), []).append(name)
    return {loaded_file: names for loaded_file, names in by_file.items() if len(names) > 1}


def _scanner_manager_class(module: ModuleType | None) -> tuple[Any | None, str | None]:
    if module is None:
        return None, "scanner_manager module was not imported"
    try:
        return getattr(module, "ScannerManager"), None
    except Exception:
        return None, traceback.format_exc()


def main() -> int:
    output: list[str] = []
    import_results: dict[str, tuple[ModuleType | None, str | None]] = {}
    verified_modules: dict[str, tuple[ModuleType | None, str | None]] = {}
    hashes: dict[str, tuple[str | None, str | None]] = {}

    _format_header(output, "Part 1: Runtime Import Environment")
    _line(output, f"cwd: {os.getcwd()}")
    _line(output, f"PYTHONPATH: {os.environ.get('PYTHONPATH', '')}")
    _line(output, "sys.path:")
    for entry in sys.path:
        _line(output, f"  {entry}")

    _format_header(output, "Part 2: Root Imports")
    for name in ROOT_IMPORTS:
        module, error = _try_import(name)
        import_results[name] = (module, error)
        if module is not None:
            _line(output, f"{name}: SUCCESS")
            _line(output, f"{name}.__file__: {_module_file(module)}")
        else:
            _line(output, f"{name}: FAILED")
            _line(output, error or "No traceback captured")

    _format_header(output, "Part 3: Loaded Module Files")
    for name in MODULES_TO_VERIFY:
        module, error = _try_import(name)
        verified_modules[name] = (module, error)
        if module is not None:
            digest, digest_error = _sha256_loaded_file(module)
            hashes[name] = (digest, digest_error)
            _line(output, f"{name}: SUCCESS")
            _line(output, f"{name}.__file__: {_module_file(module)}")
        else:
            hashes[name] = (None, "module import failed")
            _line(output, f"{name}: FAILED")
            _line(output, error or "No traceback captured")

    _format_header(output, "Part 5: Loaded backend/backend_v2 sys.modules")
    loaded = _loaded_backend_modules()
    for name, loaded_file in loaded:
        _line(output, f"{name}: {loaded_file}")

    _format_header(output, "Part 6: Scanner Manager Runtime Object IDs")
    scanner_manager_module, scanner_manager_error = verified_modules.get(
        "backend_v2.layer5_scanners.scanner_manager", (None, "not attempted")
    )
    scanner_class, scanner_class_error = _scanner_manager_class(scanner_manager_module)
    if scanner_manager_module is not None:
        _line(output, f"id(scanner_manager_module): {id(scanner_manager_module)}")
    else:
        _line(output, "id(scanner_manager_module): FAILED")
        _line(output, scanner_manager_error or "No traceback captured")

    if scanner_class is not None:
        _line(output, f"id(scanner_manager_class): {id(scanner_class)}")
    else:
        _line(output, "id(scanner_manager_class): FAILED")
        _line(output, scanner_class_error or "No traceback captured")

    _format_header(output, "Part 7: Runtime Module Verification Report")
    backend_v2_ok = import_results.get("backend_v2", (None, None))[0] is not None
    backend_ok = import_results.get("archive_backend_legacy", (None, None))[0] is not None
    duplicates = _duplicate_files(loaded)

    _line(output, f"backend_v2 import: {_status(backend_v2_ok)}")
    _line(output, f"backend import: {_status(backend_ok)}")

    _line(output, "actual module path:")
    for name, (module, error) in verified_modules.items():
        if module is not None:
            _line(output, f"  {name}: PASS {_module_file(module)}")
        else:
            _line(output, f"  {name}: FAIL")
            _line(output, error or "No traceback captured")

    _line(output, "duplicate modules:")
    if duplicates:
        _line(output, "  FAIL")
        for loaded_file, names in duplicates.items():
            _line(output, f"  {loaded_file}")
            for name in names:
                _line(output, f"    {name}")
    else:
        _line(output, "  PASS no duplicate loaded files among backend/backend_v2 modules")

    _line(output, "sha256:")
    for name, (digest, digest_error) in hashes.items():
        if digest:
            _line(output, f"  {name}: PASS {digest}")
        else:
            _line(output, f"  {name}: FAIL")
            _line(output, digest_error or "No SHA256 error captured")

    _line(output, "loaded runtime path:")
    _line(output, f"  cwd: {os.getcwd()}")
    _line(output, "  sys.path:")
    for entry in sys.path:
        _line(output, f"    {entry}")

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text("\n".join(output) + "\n", encoding="utf-8")
    _line(output, f"report_file: {REPORT_PATH}")

    failures = [
        not backend_v2_ok,
        any(module is None for module, _error in verified_modules.values()),
        scanner_manager_module is None,
        scanner_class is None,
    ]
    return 1 if any(failures) else 0


if __name__ == "__main__":
    raise SystemExit(main())
