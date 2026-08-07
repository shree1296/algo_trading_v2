"""EngineContext — shared context handed to every engine.

Gives each engine uniform access to market snapshot, time/session, config, the
event bus, metrics, logger, shared state and cache — instead of each engine
building these independently. Created once per runtime and passed to adapters.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Optional


class EngineContext:
    """Immutable-by-convention shared context for engine adapters."""

    def __init__(
        self,
        config: Optional[Dict[str, Any]] = None,
        event_bus: Any = None,
        metrics: Any = None,
        logger: Any = None,
        market_state: Optional[Dict[str, Any]] = None,
        shared_cache: Optional[Dict[str, Any]] = None,
        session: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.config: Dict[str, Any] = config or {}
        self.event_bus: Any = event_bus
        self.metrics: Any = metrics
        self.logger: Any = logger
        self.market_state: Dict[str, Any] = market_state or {}
        #: Mutable shared cache (safe under GIL for local single-user runtime).
        self.shared_cache: Dict[str, Any] = shared_cache if shared_cache is not None else {}
        self.session: Dict[str, Any] = session or {}

    # -- time / session helpers --------------------------------------------
    @property
    def now(self) -> datetime:
        return datetime.now()

    @property
    def timestamp(self) -> str:
        return self.now.isoformat()

    def is_session_open(self) -> bool:
        """Best-effort session-open check from the session map."""
        return bool(self.session.get("open", True))

    def set_market_state(self, key: str, value: Any) -> None:
        self.market_state[key] = value

    def get_market_state(self, key: str, default: Any = None) -> Any:
        return self.market_state.get(key, default)

    def cache_get(self, key: str, default: Any = None) -> Any:
        return self.shared_cache.get(key, default)

    def cache_set(self, key: str, value: Any) -> None:
        self.shared_cache[key] = value

    def snapshot(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "session_open": self.is_session_open(),
            "market_state_keys": list(self.market_state.keys()),
            "cache_keys": list(self.shared_cache.keys()),
        }
