"""EngineRegistry — explicit ENGINE.* id -> adapter mapping.

No reflection, no dynamic discovery. Adapters are registered explicitly so the
wire is easy to read and debug. The canonical metadata (engine name, layer,
contract_version) is loaded from the governance ENGINE_CONTRACT_REGISTRY so the
framework stays governance-driven.
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, Optional, Type

from .engine_contract import EngineContract

_GOVERNANCE_MACHINE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "governance",
    "machine",
)


class EngineRegistry:
    """Holds explicit ENGINE.* id -> adapter class mapping."""

    def __init__(self) -> None:
        #: engine_id -> adapter class (not yet instantiated).
        self._adapters: Dict[str, Type[EngineContract]] = {}
        #: engine_id -> canonical metadata from ENGINE_CONTRACT_REGISTRY.
        self._meta: Dict[str, Dict[str, Any]] = self._load_contract_registry()

    @staticmethod
    def _load_contract_registry() -> Dict[str, Dict[str, Any]]:
        path = os.path.join(_GOVERNANCE_MACHINE, "engine_contract_registry.json")
        if not os.path.exists(path):
            return {}
        try:
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, ValueError):
            return {}
        out: Dict[str, Dict[str, Any]] = {}
        for entry in data.get("records", []):
            eid = entry.get("id")
            if isinstance(eid, str) and eid.startswith("ENG."):
                out[eid] = entry
        return out

    def register(self, engine_id: str, adapter_cls: Type[EngineContract]) -> None:
        """Explicitly register an adapter class for a canonical ENGINE.* id."""
        self._adapters[engine_id] = adapter_cls

    def get(self, engine_id: str) -> Optional[Type[EngineContract]]:
        return self._adapters.get(engine_id)

    def has(self, engine_id: str) -> bool:
        return engine_id in self._adapters

    def ids(self) -> list[str]:
        return sorted(self._adapters.keys())

    def metadata(self, engine_id: str) -> Dict[str, Any]:
        return self._meta.get(engine_id, {})

    def canonical_ids(self) -> list[str]:
        return sorted(self._meta.keys())

    def missing_adapters(self) -> list[str]:
        """Canonical ENGINE.* ids that have no registered adapter."""
        return [eid for eid in self._meta if eid not in self._adapters]

    def unregistered_ids(self) -> list[str]:
        """Registered adapter ids that are not in the governance registry."""
        return [eid for eid in self._adapters if eid not in self._meta]

    def instantiate(self, engine_id: str, **kwargs: Any) -> Optional[EngineContract]:
        """Instantiate the adapter for engine_id, wiring engine_id/layer metadata."""
        cls = self._adapters.get(engine_id)
        if cls is None:
            return None
        obj = cls(**kwargs)
        obj.engine_id = engine_id
        meta = self._meta.get(engine_id, {})
        obj.layer = meta.get("layer", obj.layer)
        return obj
