"""Trace Validator — validates production pipeline trace continuity.

This validator is an observer only. It reads:
  - EngineTraceRecorder state (recorded passively from live EventBus events)
  - TraceIdService current/active trace_id
  - EventBus registered event types (for expected-stage mapping)

It validates:
  - Trace recording is active (recorder started)
  - Trace IDs are generated and propagated across stages
  - Stage ordering follows the canonical pipeline
  - Latency data is present on observed events
  - Failed stages correctly block downstream events (skipped-after-failure)
  - No observability gaps in the canonical stage map

Does NOT modify any production logic, services, EventBus, or trace state.
"""

from __future__ import annotations

import logging
from typing import Any

from backend_v2.core.event_bus import event_bus
from backend_v2.core.trace_id_service import trace_id_service

from .validation_models import (
    ValidationReport,
    ValidationStatus,
    RuntimeContext,
    LAYER_DEFINITIONS,
)

logger = logging.getLogger(__name__)


class TraceValidationResult:
    """Result for a single trace validation check."""

    def __init__(
        self,
        check: str,
        status: ValidationStatus,
        details: Any = None,
        errors: list[str] | None = None,
    ) -> None:
        self.check = check
        self.status = status
        self.details = details
        self.errors = errors or []


class TraceValidator:
    """Validates pipeline trace continuity via EngineTraceRecorder.

    Uses the live EngineTraceRecorder singleton (passively subscribed to
    EventBus) and TraceIdService. When offline, reports SKIPPED checks.
    """

    def __init__(self, runtime_context: RuntimeContext | None = None) -> None:
        self._runtime_context = runtime_context
        self._recorder = None
        self._load_recorder()

    def _load_recorder(self) -> None:
        """Import the live EngineTraceRecorder singleton."""
        try:
            from backend_v2.core.engine_trace import engine_trace_recorder
            self._recorder = engine_trace_recorder
        except Exception as exc:
            logger.debug("Could not import engine_trace_recorder: %s", exc)
            self._recorder = None

    def _get_eventbus(self) -> Any:
        """Get the EventBus instance (live or module-level)."""
        if self._runtime_context and self._runtime_context.is_live and self._runtime_context.event_bus is not None:
            return self._runtime_context.event_bus
        return event_bus

    def validate_trace_capture(self) -> TraceValidationResult:
        """Validate that the trace recorder is running and subscribed."""
        if self._recorder is None:
            return TraceValidationResult(
                check="trace_capture",
                status=ValidationStatus.MISSING,
                errors=["EngineTraceRecorder is not available in this process"],
            )
        started = bool(getattr(self._recorder, "_started", False))
        if not started:
            return TraceValidationResult(
                check="trace_capture",
                status=ValidationStatus.FAIL,
                details={"started": False},
                errors=["EngineTraceRecorder is not running"],
            )
        subscriptions = sorted(getattr(self._recorder, "_subscriptions", {}).keys())
        return TraceValidationResult(
            check="trace_capture",
            status=ValidationStatus.PASS,
            details={"started": True, "subscription_count": len(subscriptions)},
        )

    def validate_trace_id_propagation(self) -> TraceValidationResult:
        """Validate that a trace_id is active and propagated."""
        current_id = trace_id_service.current_id if trace_id_service else None
        if self._recorder is None or not getattr(self._recorder, "_started", False):
            return TraceValidationResult(
                check="trace_id_propagation",
                status=ValidationStatus.MISSING,
                errors=["Trace recorder not running; cannot validate propagation"],
            )
        traces = getattr(self._recorder, "_traces", {})
        if not traces:
            return TraceValidationResult(
                check="trace_id_propagation",
                status=ValidationStatus.WARNING,
                details={"active_trace_id": current_id},
                errors=["No live trace observed in this process yet"],
            )
        last_trace_id = next(reversed(traces)) if traces else None
        return TraceValidationResult(
            check="trace_id_propagation",
            status=ValidationStatus.PASS,
            details={
                "active_trace_id": current_id,
                "last_recorded_trace_id": last_trace_id,
                "trace_count": len(traces),
            },
        )

    def validate_stage_order(self) -> TraceValidationResult:
        """Validate canonical pipeline stage ordering per observed traces."""
        if self._recorder is None or not getattr(self._recorder, "_started", False):
            return TraceValidationResult(
                check="stage_order",
                status=ValidationStatus.MISSING,
                errors=["Trace recorder not running; cannot validate stage order"],
            )
        traces = list(getattr(self._recorder, "_traces", {}).values())
        if not traces:
            return TraceValidationResult(
                check="stage_order",
                status=ValidationStatus.WARNING,
                errors=["No traces observed yet"],
            )
        stage_order = getattr(self._recorder, "STAGE_ORDER", None) or []
        violations: list[str] = []
        for trace in traces[-10:]:
            observed = [e.stage for e in getattr(trace, "events", [])]
            seen: dict[str, int] = {}
            for idx, stage in enumerate(observed):
                if stage in stage_order:
                    seen.setdefault(stage, idx)
            ordered_keys = [s for s in stage_order if s in seen]
            if ordered_keys:
                positions = [seen[s] for s in ordered_keys]
                if positions != sorted(positions):
                    violations.append(
                        f"Trace {trace.trace_id} has out-of-order stages: "
                        f"{' -> '.join(observed)}"
                    )
        if violations:
            return TraceValidationResult(
                check="stage_order",
                status=ValidationStatus.FAIL,
                details={"violations": violations[:10]},
                errors=violations[:5],
            )
        return TraceValidationResult(
            check="stage_order",
            status=ValidationStatus.PASS,
            details={"validated_traces": min(len(traces), 10)},
        )

    def validate_latency_capture(self) -> TraceValidationResult:
        """Validate that latency data is captured on observed events."""
        if self._recorder is None or not getattr(self._recorder, "_started", False):
            return TraceValidationResult(
                check="latency_capture",
                status=ValidationStatus.MISSING,
                errors=["Trace recorder not running; cannot validate latency"],
            )
        events = list(getattr(self._recorder, "_events", []))
        if not events:
            return TraceValidationResult(
                check="latency_capture",
                status=ValidationStatus.WARNING,
                errors=["No events observed yet"],
            )
        with_latency = [e for e in events if getattr(e, "latency_ms", None) is not None]
        ratio = round(len(with_latency) / len(events), 3) if events else 0
        if ratio < 0.5:
            return TraceValidationResult(
                check="latency_capture",
                status=ValidationStatus.WARNING,
                details={"events": len(events), "with_latency": len(with_latency), "ratio": ratio},
                errors=["Less than 50% of observed events carry latency_ms"],
            )
        return TraceValidationResult(
            check="latency_capture",
            status=ValidationStatus.PASS,
            details={"events": len(events), "with_latency": len(with_latency), "ratio": ratio},
        )

    def validate_failure_gating(self) -> TraceValidationResult:
        """Validate that failures gate downstream stages (no orphan downstream events)."""
        if self._recorder is None or not getattr(self._recorder, "_started", False):
            return TraceValidationResult(
                check="failure_gating",
                status=ValidationStatus.MISSING,
                errors=["Trace recorder not running; cannot validate failure gating"],
            )
        traces = list(getattr(self._recorder, "_traces", {}).values())
        failing = [t for t in traces if getattr(t, "first_failure_stage", None) is not None]
        if not failing:
            return TraceValidationResult(
                check="failure_gating",
                status=ValidationStatus.PASS,
                details={"failing_traces": 0},
            )
        violations: list[str] = []
        for trace in failing[-10:]:
            downstream = getattr(trace, "downstream_events_after_failure", [])
            if downstream:
                violations.append(
                    f"Trace {trace.trace_id} had {len(downstream)} event(s) after "
                    f"failure at {trace.first_failure_stage}"
                )
        if violations:
            return TraceValidationResult(
                check="failure_gating",
                status=ValidationStatus.FAIL,
                details={"violations": violations[:10]},
                errors=violations[:5],
            )
        return TraceValidationResult(
            check="failure_gating",
            status=ValidationStatus.PASS,
            details={"failing_traces": len(failing)},
        )

    def validate_eventbus_coverage(self) -> TraceValidationResult:
        """Validate that all canonical pipeline events have trace coverage."""
        if self._recorder is None:
            return TraceValidationResult(
                check="eventbus_coverage",
                status=ValidationStatus.MISSING,
                errors=["EngineTraceRecorder is not available"],
            )
        recorder_events = set(getattr(self._recorder, "EVENT_STAGE", {}).keys())
        bus = self._get_eventbus()
        subscribers = getattr(bus, "subscribers", {})
        if callable(subscribers):
            try:
                subscribers = subscribers()
            except Exception:
                subscribers = {}
        registered = set(subscribers.keys()) if subscribers else set()
        untracked = sorted(registered - recorder_events)
        if untracked:
            return TraceValidationResult(
                check="eventbus_coverage",
                status=ValidationStatus.WARNING,
                details={"untracked_events": untracked},
                errors=[f"Events not mapped in trace recorder: {', '.join(untracked[:5])}"],
            )
        return TraceValidationResult(
            check="eventbus_coverage",
            status=ValidationStatus.PASS,
            details={"tracked_event_types": len(recorder_events)},
        )

    def validate_all(self) -> list[TraceValidationResult]:
        """Run all trace validation checks."""
        return [
            self.validate_trace_capture(),
            self.validate_trace_id_propagation(),
            self.validate_stage_order(),
            self.validate_latency_capture(),
            self.validate_failure_gating(),
            self.validate_eventbus_coverage(),
        ]

    @property
    def mode(self) -> str:
        """Return the runtime mode: 'LIVE' or 'OFFLINE'."""
        if self._runtime_context and self._runtime_context.is_live:
            return "LIVE"
        return "OFFLINE"

