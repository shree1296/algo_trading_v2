from __future__ import annotations
import logging

import gc
import importlib
import json
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any


logger = logging.getLogger(__name__)
REPORT_PATH = "backend_v2/debug_reports/runtime_event_bus_inspector.json"


def _safe_repr(x: Any, limit: int = 12000) -> str:
    try:
        s = repr(x)
    except Exception:
        s = f"<{type(x).__name__}>"
    return s if len(s) <= limit else s[:limit] + f"...[truncated {len(s)-limit}]"


def _try_callable_source(cb: Any) -> dict[str, Any] | None:
    try:
        import inspect

        if not callable(cb):
            return None
        src_file = None
        try:
            src_file = inspect.getfile(cb)
        except Exception:
            src_file = None
        src_line = None
        try:
            lines, first = inspect.getsourcelines(cb)
            src_line = first
        except Exception:
            src_line = None

        return {
            "callable_type": type(cb).__name__,
            "callable_qualname": getattr(cb, "__qualname__", None),
            "callable_module": getattr(cb, "__module__", None),
            "source_file": src_file,
            "source_line_first": src_line,
            "source_object_repr": _safe_repr(cb, 2000),
        }
    except Exception:
        return None


def _write_report(path: str, payload: Any) -> None:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(out.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    tmp.replace(out)


def _discover_event_bus_objects() -> list[Any]:
    buses: list[Any] = []
    for o in gc.get_objects():
        try:
            if not hasattr(o, "publish") and not hasattr(o, "subscribe"):
                continue
            # Heuristic: event bus objects usually have subscribe/publish methods
            if callable(getattr(o, "subscribe", None)) and callable(getattr(o, "publish", None)):
                buses.append(o)
        except Exception:
            continue
    return buses


def _extract_registrations(bus: Any) -> dict[str, Any]:
    reg: dict[str, Any] = {
        "bus_object": {
            "id": id(bus),
            "type": f"{bus.__class__.__module__}.{bus.__class__.__qualname__}",
        },
        "registered": {},
        "attributes_sample": {},
        "errors": [],
    }

    # dump interesting internal dicts/lists
    try:
        d = vars(bus)
        for k in list(d.keys())[:80]:
            reg["attributes_sample"][k] = {
                "type": type(d[k]).__name__,
                "repr": _safe_repr(d[k], 5000),
            }
    except Exception:
        logger.exception("P3-1: suppressed exception in runtime_event_bus_inspector.py:98 function=<module>")

    # common patterns for event buses: subscribers dict mapping event->callbacks
    for attr_name in ("_subscribers", "subscribers", "_callbacks", "callbacks", "_registry", "registry"):
        try:
            if hasattr(bus, attr_name):
                obj = getattr(bus, attr_name)
                # If mapping: event -> list of callbacks
                if isinstance(obj, dict):
                    for event, callbacks in list(obj.items())[:2000]:
                        cb_list = []
                        try:
                            if isinstance(callbacks, (list, tuple, set)):
                                iter_cbs = list(callbacks)
                            else:
                                iter_cbs = [callbacks]
                            for cb in iter_cbs:
                                cb_list.append(
                                    {
                                        "id": id(cb),
                                        "callback_repr": _safe_repr(cb, 2000),
                                        **(_try_callable_source(cb) or {}),
                                    }
                                )
                        except Exception as e:
                            cb_list.append({"error": f"{type(e).__name__}: {e}"})
                        reg["registered"][str(event)] = cb_list
                else:
                    reg["registered"][attr_name] = {
                        "repr": _safe_repr(obj, 5000),
                        "type": type(obj).__name__,
                    }
        except Exception as e:
            reg["errors"].append(f"{attr_name}: {type(e).__name__}: {e}")

    return reg


def main() -> None:
    started = time.time()

    # Try to import the canonical event_bus first (if available)
    imported_bus = None
    imported_error = None
    try:
        eb_mod = importlib.import_module("backend_v2.core.event_bus")
        imported_bus = getattr(eb_mod, "event_bus", None)
    except Exception as e:
        imported_error = f"{type(e).__name__}: {e}"

    buses = _discover_event_bus_objects()
    if imported_bus is not None and imported_bus not in buses:
        buses.insert(0, imported_bus)

    payload: dict[str, Any] = {
        "generated_at_epoch": time.time(),
        "generated_at_iso": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "duration_sec": None,
        "imported_event_bus_attempt": {
            "imported": imported_bus is not None,
            "error": imported_error,
            "bus_object_id": id(imported_bus) if imported_bus is not None else None,
        },
        "event_bus_objects_found": [],
        "heuristic_note": "Extracts internal attributes likely containing subscriber registrations."
    }

    for bus in buses:
        try:
            payload["event_bus_objects_found"].append(_extract_registrations(bus))
        except Exception as e:
            payload["event_bus_objects_found"].append({
                "bus_object": {"id": id(bus), "type": f"{bus.__class__.__module__}.{bus.__class__.__qualname__}"},
                "error": f"{type(e).__name__}: {e}",
            })

    payload["duration_sec"] = round(time.time() - started, 6)
    _write_report(REPORT_PATH, payload)
    print(f"Wrote: {REPORT_PATH}")


if __name__ == "__main__":
    main()

