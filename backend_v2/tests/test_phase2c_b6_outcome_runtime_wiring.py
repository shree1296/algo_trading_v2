"""Phase 2C (B6) — OutcomeRuntime production-wiring verification.

Goal
----
Prove that the canonical Layer 10 OutcomeRuntime is ACTIVE in the production
bootstrap graph (LifecycleManager._bootstrap_layer10), so that evaluated
prediction outcomes are actually persisted in the live runtime.

This supplements the unit-level contract test in ``test_layer10_outcomes.py``
(``test_runtime_subscribes_to_events``) which verifies the OutcomeRuntime
subscribes ONLY to final-lifecycle events.

What this test verifies (verified existing contracts only — no new architecture):
  1. ``_bootstrap_layer10`` instantiates and REGISTERS the outcome_runtime
     service in both the ServiceRegistry and DependencyContainer.
  2. ``_bootstrap_layer10`` calls ``OutcomeRuntime.initialize()`` so the
     PREDICTION_EVALUATED_EVENT subscription is ACTIVE in production.
  3. The registered OutcomeRuntime is the canonical final persistence consumer
     and does NOT consume the intermediate PROBABILITY_UPDATED_EVENT (that is
     owned by SignalManager.handle_probability / CurrentDecisionService).
"""

from __future__ import annotations

from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.event_bus import EventBus
from backend_v2.core.registry import ServiceRegistry
from backend_v2.layer10_outcomes.outcome_runtime import OutcomeRuntime


def _bootstrap_layer10_fixture():
    """Register a fresh event_bus + build a LifecycleManager for Layer 10."""
    from backend_v2.core.lifecycle import LifecycleManager
    from backend_v2.layer0.health_manager import HealthManager

    event_bus = EventBus()
    service_registry = ServiceRegistry()
    dependency_container = DependencyContainer()
    dependency_container.register("event_bus", event_bus)
    service_registry.register("event_bus", event_bus)

    lifecycle = LifecycleManager(
        health_manager=HealthManager(),
        service_registry=service_registry,
        dependency_container=dependency_container,
    )
    return lifecycle, event_bus, service_registry, dependency_container


def test_b6_bootstrap_layer10_registers_and_initializes_outcome_runtime():
    """The production bootstrap must register + initialize OutcomeRuntime.

    This is the smallest authorized remediation for the lifecycle gap: reuse
    the existing OutcomeRuntime, its event names, contracts, and identity
    semantics. No new engine/model is created.
    """
    lifecycle, event_bus, service_registry, dependency_container = (
        _bootstrap_layer10_fixture()
    )

    # Invoke the exact production bootstrap method for Layer 10.
    lifecycle._bootstrap_layer10()

    # 1) OutcomeRuntime must be registered in both registries.
    assert service_registry.has("outcome_runtime")
    assert dependency_container.resolve("outcome_runtime") is not None

    outcome_runtime = dependency_container.resolve("outcome_runtime")
    assert isinstance(outcome_runtime, OutcomeRuntime)

    # 2) The runtime must be initialized (idempotent subscribe active).
    assert outcome_runtime._initialized is True

    # 3) Final-lifecycle subscriptions are active in the production bus.
    subs = event_bus.subscribers or {}
    assert "PREDICTION_EVALUATED_EVENT" in subs
    assert "TRADE_EXECUTED_EVENT" in subs
    assert "POSITION_CLOSED_EVENT" in subs

    # 4) OutcomeRuntime is NOT an intermediate consumer.
    assert "PROBABILITY_UPDATED_EVENT" not in subs

    # 5) The final persistence consumer chain is present in the registries.
    assert service_registry.has("outcome_manager")
    assert service_registry.has("prediction_repository")
    assert service_registry.has("outcome_repository")
    assert service_registry.has("prediction_lifecycle_manager")
    assert service_registry.has("learning_dataset_builder")


def test_b6_outcome_runtime_uses_same_event_bus_as_manager():
    """Container-scoped OutcomeRuntime shares the production event bus."""
    lifecycle, event_bus, _service_registry, dependency_container = (
        _bootstrap_layer10_fixture()
    )
    lifecycle._bootstrap_layer10()

    outcome_runtime = dependency_container.resolve("outcome_runtime")
    outcome_manager = dependency_container.resolve("outcome_manager")

    # Runtime and manager are wired to the SAME event bus instance.
    assert outcome_runtime.bus is event_bus
    assert outcome_manager.event_bus is event_bus
