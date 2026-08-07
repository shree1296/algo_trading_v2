"""EngineContract — common lifecycle interface for all engines.

Phase 2 — lean. Every engine (whether wrapped by a thin adapter or the generic
adapter) presents this uniform interface. Business logic is NOT moved here; the
contract only standardizes lifecycle + health + processing.

State model (simple, per the approved lean design):
    CREATED -> READY -> RUNNING -> STOPPED
       \------> FAILED (from any of READY/RUNNING)
"""

from __future__ import annotations

import enum
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional


class EngineState(str, enum.Enum):
    CREATED = "CREATED"
    READY = "READY"
    RUNNING = "RUNNING"
    STOPPED = "STOPPED"
    FAILED = "FAILED"

    def __str__(self) -> str:  # pragma: no cover - trivial
        return self.value


# Allowed transitions: {from_state: {set of allowed next states}}
_ALLOWED_TRANSITIONS: Dict[EngineState, set[EngineState]] = {
    EngineState.CREATED: {EngineState.READY, EngineState.FAILED},
    EngineState.READY: {EngineState.RUNNING, EngineState.STOPPED, EngineState.FAILED},
    EngineState.RUNNING: {EngineState.STOPPED, EngineState.FAILED, EngineState.READY},
    EngineState.STOPPED: {EngineState.READY, EngineState.FAILED},
    EngineState.FAILED: {EngineState.READY},
}


def assert_valid_transition(current: EngineState, next_state: EngineState) -> None:
    """Raise ValueError if the transition is not allowed by the state model."""
    if next_state not in _ALLOWED_TRANSITIONS.get(current, set()):
        raise ValueError(
            f"Invalid engine state transition: {current.value} -> {next_state.value}"
        )


class EngineContract(ABC):
    """Uniform lifecycle/health/process interface for a trading engine."""

    #: Canonical governance id, e.g. ``ENG.FEATURE`` (from engine_contract_registry).
    engine_id: str = ""
    #: Layer name, e.g. ``layer4_features``.
    layer: str = ""
    #: runtime_class from engine_runtime_spec (ingest|compute|decision|broker).
    runtime_class: str = "compute"

    def __init__(self) -> None:
        self._state: EngineState = EngineState.CREATED

    # -- lifecycle ---------------------------------------------------------
    def _transition(self, next_state: EngineState) -> None:
        assert_valid_transition(self._state, next_state)
        self._state = next_state

    @property
    def state(self) -> EngineState:
        return self._state

    @abstractmethod
    def initialize(self) -> None:
        """Allocate resources / bind dependencies. CREATED -> READY."""

    def start(self) -> None:
        """Begin running. READY -> RUNNING."""
        self._transition(EngineState.RUNNING)

    def stop(self) -> None:
        """Stop running. RUNNING -> STOPPED."""
        self._transition(EngineState.STOPPED)

    def dispose(self) -> None:
        """Release resources. Any active state -> STOPPED."""
        self._state = EngineState.STOPPED

    # -- health -------------------------------------------------------------
    @abstractmethod
    def health(self) -> Dict[str, Any]:
        """Return a health snapshot: {"status": "OK"|"WARNING"|"DEGRADED"|"FAILED", ...}."""

    # -- processing ---------------------------------------------------------
    def process(self, event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Process a single event. Default no-op; engines override."""
        return None

    # -- metadata -----------------------------------------------------------
    def describe(self) -> Dict[str, Any]:
        return {
            "engine_id": self.engine_id,
            "layer": self.layer,
            "runtime_class": self.runtime_class,
            "state": self._state.value,
        }
