from __future__ import annotations

from backend_v2.core.engine_trace import EngineTraceRecorder


def test_trace_reuses_explicit_trace_id_and_records_stage_latency() -> None:
    recorder = EngineTraceRecorder()

    event = recorder.record_event(
        "SCANNER_CANDIDATE_EVENT",
        {"trace_id": "TRACE-1", "symbol": "NIFTY", "strike": 24500, "latency_ms": 12},
    )
    recorder.record_event(
        "PROBABILITY_UPDATED_EVENT",
        {"trace_id": "TRACE-1", "symbol": "NIFTY", "probability": 71.5, "latency_ms": 3.5},
    )

    snapshot = recorder.snapshot()

    assert event is not None
    assert event.trace_id == "TRACE-1"
    assert snapshot["trace_count"] == 1
    assert snapshot["traces"][0]["trace_id"] == "TRACE-1"
    assert snapshot["service_health"]["Scanner"]["average_latency_ms"] == 12
    assert snapshot["service_health"]["Probability Engine"]["average_latency_ms"] == 3.5


def test_first_failure_owns_rejection_and_downstream_is_marked_skipped() -> None:
    recorder = EngineTraceRecorder()

    recorder.record_event("SCANNER_CANDIDATE_EVENT", {"trace_id": "TRACE-2", "symbol": "BANKNIFTY"})
    recorder.record_event(
        "RISK_BLOCKED_EVENT",
        {"trace_id": "TRACE-2", "symbol": "BANKNIFTY", "reasons": ["max loss exceeded"]},
    )
    downstream = recorder.record_event("ORDER_EXECUTED_EVENT", {"trace_id": "TRACE-2", "symbol": "BANKNIFTY"})

    trace = recorder.snapshot()["traces"][0]

    assert trace["first_failure_stage"] == "Risk Engine"
    assert trace["first_failure_reason"] == "max loss exceeded"
    assert downstream is not None
    assert downstream.status == "SKIPPED"
    assert downstream.skipped_after_failure is True
    assert trace["downstream_events_after_failure"][0]["event_type"] == "ORDER_EXECUTED_EVENT"
    assert "Order Manager" in trace["downstream_skipped_stages"]


def test_candidate_key_generates_stable_trace_id_when_event_has_no_trace_id() -> None:
    recorder = EngineTraceRecorder()

    first = recorder.record_event("SCANNER_CANDIDATE_EVENT", {"symbol": "NIFTY", "strike": 24500, "option_type": "CE"})
    second = recorder.record_event("PROBABILITY_UPDATED_EVENT", {"symbol": "NIFTY", "strike": 24500, "option_type": "CE"})

    assert first is not None
    assert second is not None
    assert first.trace_id == second.trace_id
    assert recorder.snapshot()["trace_count"] == 1

