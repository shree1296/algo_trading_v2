"""Phase 2C (B5) — Final production fix: canonical EV lineage + entry contract.

Proves the B5 exit criteria against the ACTUAL runtime wiring:

  D — STRATEGY-DEFINED ENTRY PRICE
      payload["entry_price"] is the ONLY accepted entry source (numeric,
      finite, > 0, supplied upstream). ltp / spot / entry must NEVER
      substitute for it. Missing/invalid entry_price => no decision_artifact
      allocation, no EV invocation, no DecisionTrace, no decision_trace_id.

  DECISIONTRACE IDENTITY
      EVEngine remains the ONLY DecisionTrace producer.
        DecisionTrace.trace_id          == decision_artifact_id (fresh UUID)
        DecisionTrace.trace_id          != DecisionTrace.lifecycle_trace_id
        DecisionTrace.lifecycle_trace_id == trace_id_service.current_id

  CANONICAL WIRING
      ONE canonical EVRepository -> EVEngine pair, constructed by the
      LifecycleManager bootstrap BEFORE the Layer 5 pipeline wiring, so the
      SAME instance is injected into SignalManager / SignalRuntime (Layer 7)
      and OpportunityAllocator / CapitalCompetition / CapitalEngine (Layer 19).
      No singleton/global, no duplicate live instance.

Only synthetic entry_price is used in these tests (no real strategy caller).
"""
from __future__ import annotations

import math
import uuid
from unittest import mock

from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.event_bus import EventBus
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.registry import ServiceRegistry
from backend_v2.core.trace_id_service import trace_id_service
from backend_v2.layer0.health_manager import HealthManager
from backend_v2.layer19_capital.decision_trace import DecisionTrace
from backend_v2.layer19_capital.ev_engine import EVEngine
from backend_v2.layer7_signals.confirmation_engine import ConfirmationEngine
from backend_v2.layer7_signals.entry_signal import EntrySignal
from backend_v2.layer7_signals.exit_signal import ExitSignal
from backend_v2.layer7_signals.risk_filter import RiskFilter
from backend_v2.layer7_signals.signal_engine import SignalEngine
from backend_v2.layer7_signals.signal_manager import SignalManager


class _RecordingEVEngine:
    """Real EVEngine wrapper that records every B5 invocation."""

    def __init__(self, real: EVEngine) -> None:
        self._real = real
        self.calls: list[dict] = []

    def compute_ev(self, payload, decision_artifact_id=None, entry_price=None):
        self.calls.append(
            {
                "decision_artifact_id": decision_artifact_id,
                "entry_price": entry_price,
            }
        )
        return self._real.compute_ev(
            payload, decision_artifact_id, entry_price=entry_price
        )

    def enrich(self, item, decision_artifact_id=None, entry_price=None):
        return self._real.enrich(item, decision_artifact_id, entry_price=entry_price)

    @property
    def repository(self):
        return self._real.repository


class _FailingEVEngine:
    """EVEngine whose compute_ev raises (orphan safety: no ids downstream)."""

    def compute_ev(self, payload, decision_artifact_id=None, entry_price=None):
        raise RuntimeError("simulated EV failure")

    def enrich(self, item, decision_artifact_id=None, entry_price=None):
        raise RuntimeError("simulated EV failure")

    @property
    def repository(self):
        raise RuntimeError("no repository")


class _NoTraceEVEngine:
    """EVEngine that returns a result WITHOUT a DecisionTrace (orphan safety)."""

    def __init__(self) -> None:
        self.calls = 0

    def compute_ev(self, payload, decision_artifact_id=None, entry_price=None):
        self.calls += 1
        return _NoTraceEVResult()

    def enrich(self, item, decision_artifact_id=None, entry_price=None):
        return None

    @property
    def repository(self):
        return None


class _NoTraceEVResult:
    decision_trace = None
    ev = 1.0
    decision = "ENTER"
    decision_state = "ALLOCATED"


def _ev_payload(**overrides) -> dict:
    payload = {
        "probability": 70.0,
        "confidence": 65.0,
        "symbol": "NIFTY25FEB",
        "opportunity_id": "opp-1",
        "strategy": "Momentum",
        "target": 110.0,
        "stop_loss": 95.0,
    }
    payload.update(overrides)
    return payload


def _bootstrap() -> LifecycleManager:
    lifecycle = LifecycleManager(
        health_manager=HealthManager(),
        service_registry=ServiceRegistry(),
        dependency_container=DependencyContainer(),
    )
    lifecycle.bootstrap()
    return lifecycle


# --------------------------------------------------------------------------- #
# 1-4. EVEngine direct — valid B5 decision + DecisionTrace identity
# --------------------------------------------------------------------------- #
def test_b5_valid_entry_price_creates_decision_trace():
    artifact_id = str(uuid.uuid4())
    result = EVEngine().compute_ev(
        _ev_payload(),
        decision_artifact_id=artifact_id,
        entry_price=100.0,
    )
    assert isinstance(result.decision_trace, DecisionTrace)
    assert result.calculation_status == "SUCCESS"
    assert result.decision_trace.probability > 0
    assert result.decision_trace.trace_id is not None


def test_b5_decisiontrace_trace_id_equals_artifact_id():
    artifact_id = str(uuid.uuid4())
    result = EVEngine().compute_ev(
        _ev_payload(),
        decision_artifact_id=artifact_id,
        entry_price=100.0,
    )
    assert result.decision_trace.trace_id == artifact_id


def test_b5_decisiontrace_trace_id_distinct_from_lifecycle_trace():
    trace_id_service.clear()
    lifecycle_id = trace_id_service.next_id()
    artifact_id = str(uuid.uuid4())
    result = EVEngine().compute_ev(
        _ev_payload(),
        decision_artifact_id=artifact_id,
        entry_price=100.0,
    )
    assert result.decision_trace.trace_id == artifact_id
    assert result.decision_trace.trace_id != lifecycle_id
    assert result.decision_trace.lifecycle_trace_id == lifecycle_id
    trace_id_service.clear()


def test_b5_lifecycle_trace_preserved_separately():
    trace_id_service.clear()
    lifecycle_id = trace_id_service.next_id()
    result_a = EVEngine().compute_ev(
        _ev_payload(opportunity_id="opp-A"),
        decision_artifact_id="art-A",
        entry_price=100.0,
    )
    result_b = EVEngine().compute_ev(
        _ev_payload(opportunity_id="opp-B"),
        decision_artifact_id="art-B",
        entry_price=100.0,
    )
    assert result_a.decision_trace.lifecycle_trace_id == lifecycle_id
    assert result_b.decision_trace.lifecycle_trace_id == lifecycle_id
    assert result_a.decision_trace.trace_id == "art-A"
    assert result_b.decision_trace.trace_id == "art-B"
    assert result_a.decision_trace.trace_id != result_b.decision_trace.trace_id
    trace_id_service.clear()


# --------------------------------------------------------------------------- #
# SignalManager live-path helper (B5 caller: receives + validates entry_price)
# --------------------------------------------------------------------------- #
def _signal_manager_with(ev_engine) -> tuple[SignalManager, EventBus, _RecordingEVEngine]:
    bus = EventBus()
    signal_engine = SignalEngine(
        entry_signal=EntrySignal(),
        exit_signal=ExitSignal(),
        risk_filter=RiskFilter(),
        confirmation_engine=ConfirmationEngine(),
    )
    if ev_engine is None:
        ev_engine = _RecordingEVEngine(EVEngine())
    manager = SignalManager(bus=bus, signal_engine=signal_engine, ev_engine=ev_engine)
    manager.initialize()
    return manager, bus, ev_engine


def _publish_probability(manager: SignalManager, bus: EventBus, payload: dict) -> dict:
    published: list[dict] = []
    bus.subscribe("SIGNAL_GENERATED_EVENT", lambda p: published.append(p))
    bus.publish_sync("PROBABILITY_UPDATED_EVENT", payload)
    assert published, "no signal was published"
    return published[0]


# --------------------------------------------------------------------------- #
# 5-8. Missing / invalid / fallback entry_price => NO EV invocation
# --------------------------------------------------------------------------- #
def test_b5_missing_entry_price_causes_no_ev_call():
    manager, bus, ev = _signal_manager_with(None)
    payload = _ev_payload()
    payload.pop("target")
    payload.pop("stop_loss")
    assert "entry_price" not in payload
    out = _publish_probability(manager, bus, payload)
    assert ev.calls == []
    assert "decision_artifact_id" not in out
    assert "decision_trace_id" not in out


def test_b5_zero_entry_price_causes_no_ev_call():
    manager, bus, ev = _signal_manager_with(None)
    out = _publish_probability(manager, bus, _ev_payload(entry_price=0.0))
    assert ev.calls == []
    assert "decision_artifact_id" not in out
    assert "decision_trace_id" not in out


def test_b5_negative_entry_price_causes_no_ev_call():
    manager, bus, ev = _signal_manager_with(None)
    out = _publish_probability(manager, bus, _ev_payload(entry_price=-5.0))
    assert ev.calls == []
    assert "decision_artifact_id" not in out


def test_b5_invalid_entry_price_causes_no_ev_call():
    manager, bus, ev = _signal_manager_with(None)
    out = _publish_probability(manager, bus, _ev_payload(entry_price="not-a-number"))
    assert ev.calls == []
    assert "decision_artifact_id" not in out


def test_b5_ltp_spot_entry_cannot_become_entry_price():
    manager, bus, ev = _signal_manager_with(None)
    # ltp / spot / entry are all present but entry_price is NOT: forbidden
    # fallbacks must NOT produce an EV decision.
    payload = _ev_payload(ltp=90.0, spot=95.0, entry=80.0)
    assert "entry_price" not in payload
    out = _publish_probability(manager, bus, payload)
    assert ev.calls == []
    assert "decision_artifact_id" not in out
    assert "decision_trace_id" not in out


def test_b5_zero_probability_causes_no_ev_call():
    manager, bus, ev = _signal_manager_with(None)
    out = _publish_probability(
        manager, bus, _ev_payload(probability=0.0, entry_price=100.0)
    )
    assert ev.calls == []
    assert "decision_artifact_id" not in out
    assert "decision_trace_id" not in out
    # entry_price preservation is independent of EV allocation.
    assert out["entry_price"] == 100.0


def test_b5_negative_probability_causes_no_ev_call():
    manager, bus, ev = _signal_manager_with(None)
    out = _publish_probability(
        manager, bus, _ev_payload(probability=-0.5, entry_price=100.0)
    )
    assert ev.calls == []
    assert "decision_artifact_id" not in out
    assert "decision_trace_id" not in out


# --------------------------------------------------------------------------- #
# 9. Explicit entry_price wins even if ltp/spot/entry differ
# --------------------------------------------------------------------------- #
def test_b5_explicit_entry_price_wins_over_ltp():
    manager, bus, ev = _signal_manager_with(None)
    out = _publish_probability(
        manager,
        bus,
        _ev_payload(entry_price=100.0, ltp=90.0, spot=95.0, entry=80.0),
    )
    # Exactly one B5 EV invocation, with the explicit validated entry price.
    assert len(ev.calls) == 1
    assert ev.calls[0]["entry_price"] == 100.0
    assert ev.calls[0]["decision_artifact_id"] is not None
    # DecisionTrace identity is propagated downstream.
    assert out["decision_artifact_id"] == ev.calls[0]["decision_artifact_id"]
    assert out["decision_trace_id"] == ev.calls[0]["decision_artifact_id"]
    # The EV math used entry_price=100.0 (avg_win = |110-100|/100 = 0.1), NOT
    # ltp=90.0 (which would give avg_win = |110-90|/90 = 0.2222).
    record = ev.repository.recent(1)[0]
    assert abs(record["average_win"] - 0.1) < 1e-6


def test_b5_explicit_entry_price_preserved_in_signal_generated_event():
    manager, bus, ev = _signal_manager_with(None)
    out = _publish_probability(
        manager,
        bus,
        _ev_payload(entry_price=100.0, ltp=90.0, spot=95.0, entry=80.0),
    )
    # Exactly one B5 EV invocation => exactly one artifact for one payload.
    assert len(ev.calls) == 1
    assert out["decision_artifact_id"] == ev.calls[0]["decision_artifact_id"]
    # The authoritative upstream entry_price survives UNCHANGED into
    # SIGNAL_GENERATED_EVENT and is never replaced by ltp / spot / entry.
    assert out["entry_price"] == 100.0
    # DecisionTrace identity is the single source of the published ids.
    assert out["decision_trace_id"] == out["decision_artifact_id"]


def test_b5_failed_ev_produces_no_downstream_artifact():
    manager, bus, _ = _signal_manager_with(_FailingEVEngine())
    out = _publish_probability(manager, bus, _ev_payload(entry_price=100.0))
    # A failed EV invocation must NOT leak the allocated UUID downstream.
    assert "decision_artifact_id" not in out
    assert "decision_trace_id" not in out


def test_b5_ev_without_decision_trace_produces_no_downstream_artifact():
    no_trace = _NoTraceEVEngine()
    manager, bus, _ = _signal_manager_with(no_trace)
    out = _publish_probability(manager, bus, _ev_payload(entry_price=100.0))
    # EV ran but produced no DecisionTrace => no artifact/trace identity.
    assert no_trace.calls == 1
    assert "decision_artifact_id" not in out
    assert "decision_trace_id" not in out


# --------------------------------------------------------------------------- #
# 10-12. Canonical bootstrap wiring
# --------------------------------------------------------------------------- #
def test_b5_signal_manager_receives_canonical_ev_engine():
    lifecycle = _bootstrap()
    signal_manager = lifecycle.service_registry.get("signal_manager")
    ev_engine = lifecycle.service_registry.get("ev_engine")
    assert signal_manager is not None
    assert ev_engine is not None
    assert signal_manager.ev_engine is ev_engine
    signal_runtime = lifecycle.service_registry.get("signal_runtime")
    assert signal_runtime.ev_engine is ev_engine


def test_b5_layer19_consumers_share_canonical_ev_engine():
    lifecycle = _bootstrap()
    ev_engine = lifecycle.service_registry.get("ev_engine")
    ev_repository = lifecycle.service_registry.get("ev_repository")
    capital_engine = lifecycle.service_registry.get("capital_engine")
    opportunity_allocator = lifecycle.service_registry.get("opportunity_allocator")
    assert ev_engine is not None
    assert ev_repository is not None
    assert capital_engine.ev_engine is ev_engine
    assert opportunity_allocator.ev_engine is ev_engine
    assert capital_engine.competition.ev_engine is ev_engine
    assert capital_engine.opportunity_allocator.ev_engine is ev_engine
    assert ev_engine.repository is ev_repository


def test_b5_no_unintended_duplicate_live_ev_construction():
    import backend_v2.layer19_capital.ev_engine as ev_mod
    import backend_v2.layer19_capital.ev_repository as repo_mod

    orig_engine = ev_mod.EVEngine
    orig_repo = repo_mod.EVRepository
    counts = {"engine": 0, "repo": 0}

    def counted_engine(*args, **kwargs):
        counts["engine"] += 1
        return orig_engine(*args, **kwargs)

    def counted_repo(*args, **kwargs):
        counts["repo"] += 1
        return orig_repo(*args, **kwargs)

    with mock.patch.object(ev_mod, "EVEngine", side_effect=counted_engine):
        with mock.patch.object(repo_mod, "EVRepository", side_effect=counted_repo):
            lifecycle = _bootstrap()

    # A full production bootstrap must construct exactly ONE live EVRepository
    # and ONE live EVEngine (shared by Layer 7 and Layer 19).
    assert counts["engine"] == 1, f"EVEngine constructed {counts['engine']} times"
    assert counts["repo"] == 1, f"EVRepository constructed {counts['repo']} times"
    signal_manager = lifecycle.service_registry.get("signal_manager")
    ev_engine = lifecycle.service_registry.get("ev_engine")
    assert signal_manager.ev_engine is ev_engine
