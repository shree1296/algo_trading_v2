"""Health — centralized engine health aggregation.

Provides a single dashboard: { engine: OK | WARNING | DEGRADED | FAILED }.
Each engine's ``health()`` returns {"status": ...} plus optional detail; this
module aggregates them and derives an overall runtime health state.
"""

from __future__ import annotations

from typing import Any, Dict, List

#: Ordered severity ranking (higher = worse).
_SEVERITY_ORDER = {"OK": 0, "WARNING": 1, "DEGRADED": 2, "FAILED": 3}


class HealthManager:
    """Aggregates per-engine health into a single dashboard."""

    def __init__(self, registry: Any = None) -> None:
        self._registry = registry
        self._overrides: Dict[str, str] = {}

    def set_components(self, registry: Any) -> None:
        self._registry = registry

    def components(self) -> List[Any]:
        if self._registry is None:
            return []
        out: List[Any] = []
        for engine_id in self._registry.ids():
            adapter = self._registry._adapters.get(engine_id)
            if adapter is not None:
                out.append(adapter)
        return out

    def _normalize(self, status: str) -> str:
        s = (status or "OK").upper()
        return s if s in _SEVERITY_ORDER else "OK"

    def health_of(self, engine_id: str) -> Dict[str, Any]:
        """Health of a single engine by id."""
        if self._registry is None:
            return {"engine": engine_id, "status": "OK"}
        adapter = getattr(self._registry, "_adapters", {}).get(engine_id)
        if adapter is None:
            return {"engine": engine_id, "status": "FAILED", "reason": "no adapter"}
        try:
            raw = adapter.health()
        except Exception as exc:  # pragma: no cover - defensive
            return {"engine": engine_id, "status": "FAILED", "reason": str(exc)}
        status = self._override(engine_id, self._normalize(raw.get("status")))
        detail = {k: v for k, v in raw.items() if k != "status"}
        return {"engine": engine_id, "status": status, **detail}

    def _override(self, engine_id: str, status: str) -> str:
        ov = self._overrides.get(engine_id)
        if ov is None:
            return status
        # Override only makes it worse, never better.
        if _SEVERITY_ORDER[ov] > _SEVERITY_ORDER[status]:
            return ov
        return status

    def set_override(self, engine_id: str, status: str) -> None:
        self._overrides[engine_id] = self._normalize(status)

    def clear_override(self, engine_id: str) -> None:
        self._overrides.pop(engine_id, None)

    def dashboard(self) -> Dict[str, Any]:
        per_engine: Dict[str, str] = {}
        worst = 0
        for engine_id in self._registry.ids() if self._registry else []:
            h = self.health_of(engine_id)
            status = h["status"]
            per_engine[engine_id] = status
            worst = max(worst, _SEVERITY_ORDER[status])
        overall = "OK"
        for name, rank in _SEVERITY_ORDER.items():
            if rank == worst:
                overall = name
                break
        return {"overall": overall, "engines": per_engine}

    def summary(self) -> Dict[str, Any]:
        dash = self.dashboard()
        counts: Dict[str, int] = {}
        for status in dash["engines"].values():
            counts[status] = counts.get(status, 0) + 1
        return {"overall": dash["overall"], "counts": counts, "engines": dash["engines"]}
