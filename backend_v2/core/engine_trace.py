"""Passive production pipeline tracing for backend_v2.

The recorder is an observer only. It subscribes to existing EventBus events,
records what the live engines publish, and never publishes events or changes
pipeline decisions.
"""

from __future__ import annotations

import logging
import time
from collections import OrderedDict, defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable
from zoneinfo import ZoneInfo

from backend_v2.core.event_bus import event_bus

logger = logging.getLogger(__name__)

MAX_TRACES = 500
MAX_EVENTS = 5000

STAGE_ORDER = [
    "Market Feed",
    "Scanner",
    "Feature Engineering",
    "Probability Engine",
    "Brain Engine",
    "Liquidity Check",
    "Risk Engine",
    "Adaptive Engine",
    "Decision",
    "Order Manager",
    "Broker",
    "Exchange Fill",
    "Portfolio",
    "Trade Journal",
    "WebSocket",
    "Dashboard V2",
    "Winning Edge",
]

EVENT_STAGE: dict[str, str] = {
    "TICK_UPDATE_EVENT": "Market Feed",
    "OPTION_CHAIN_UPDATED_EVENT": "Scanner",
    "SCANNER_CANDIDATE_EVENT": "Scanner",
    "SCANNER_PROGRESS_EVENT": "Scanner",
    "SCANNER_STAGE_EVENT": "Scanner",
    "SCANNER_REJECT_EVENT": "Scanner",
    "FEATURE_VECTOR_UPDATED_EVENT": "Feature Engineering",
    "PROBABILITY_UPDATED_EVENT": "Probability Engine",
    "PROBABILITY_ENGINE_FAILED": "Probability Engine",
    "SIGNAL_GENERATED_EVENT": "Brain Engine",
    "RISK_ENGINE_INVOKED": "Risk Engine",
    "RISK_APPROVED_EVENT": "Risk Engine",
    "RISK_BLOCKED_EVENT": "Risk Engine",
    "ADAPTIVE_FILTER_PASS": "Adaptive Engine",
    "ADAPTIVE_FILTER_FAIL": "Adaptive Engine",
    "AUTO_TRADING_APPROVED_EVENT": "Decision",
    "AUTO_TRADING_BLOCKED_EVENT": "Decision",
    "ORDER_BUILD_STARTED": "Order Manager",
    "ORDER_VALIDATED": "Order Manager",
    "ORDER_SUBMITTED": "Broker",
    "ORDER_REJECTED": "Broker",
    "ORDER_EXECUTED_EVENT": "Exchange Fill",
    "EXECUTION_CREATED_EVENT": "Portfolio",
    "POSITION_OPENED": "Portfolio",
    "POSITION_CLOSED": "Trade Journal",
    "TRADE_RECORDED": "Trade Journal",
    "EDGE_RECALCULATED": "Winning Edge",
}

OBSERVED_EVENTS = tuple(EVENT_STAGE.keys())


@dataclass
class TraceEvent:
    trace_id: str
    event_type: str
    stage: str
    status: str
    reason: str
    symbol: str
    candidate: dict[str, Any]
    latency_ms: float | None
    timestamp: str
    monotonic_time: float
    skipped_after_failure: bool = False


@dataclass
class TraceState:
    trace_id: str
    candidate_key: str
    created_at: str
    candidate: dict[str, Any] = field(default_factory=dict)
    events: list[TraceEvent] = field(default_factory=list)
    first_failure_stage: str | None = None
    first_failure_reason: str | None = None
    downstream_events_after_failure: list[dict[str, Any]] = field(default_factory=list)


def utc_timestamp() -> str:
    now = datetime.now(timezone.utc)
    return now.strftime("%Y-%m-%dT%H:%M:%S.") + f"{now.microsecond // 1000:03d}Z"


def _as_dict(payload: Any) -> dict[str, Any]:
    if isinstance(payload, dict):
        return dict(payload)
    if payload is None:
        return {}
    data: dict[str, Any] = {}
    for name in (
        "symbol",
        "strike",
        "option_type",
        "side",
        "action",
        "message",
        "reason",
        "reasons",
        "trace_id",
        "metadata",
    ):
        if hasattr(payload, name):
            data[name] = getattr(payload, name)
    return data


def extract_trace_id(payload: dict[str, Any]) -> str | None:
    metadata = payload.get("metadata")
    values = [
        payload.get("trace_id"),
        payload.get("traceId"),
        payload.get("candidate_id"),
        payload.get("signal_id"),
        metadata.get("trace_id") if isinstance(metadata, dict) else None,
        metadata.get("traceId") if isinstance(metadata, dict) else None,
    ]
    for value in values:
        if value not in (None, ""):
            return str(value)
    return None


def candidate_key(payload: dict[str, Any]) -> str:
    metadata = payload.get("metadata") if isinstance(payload.get("metadata"), dict) else {}
    symbol = payload.get("symbol") or metadata.get("symbol") or payload.get("underlying") or "UNKNOWN"
    strike = payload.get("strike") or metadata.get("strike") or payload.get("strike_price") or ""
    option_type = (
        payload.get("option_type")
        or payload.get("optionType")
        or payload.get("side")
        or payload.get("action")
        or metadata.get("option_type")
        or ""
    )
    expiry = payload.get("expiry") or metadata.get("expiry") or ""
    return "|".join(str(part) for part in (symbol, expiry, strike, option_type))


def candidate_snapshot(payload: dict[str, Any]) -> dict[str, Any]:
    metadata = payload.get("metadata") if isinstance(payload.get("metadata"), dict) else {}
    keys = [
        "symbol",
        "underlying",
        "strike",
        "strike_price",
        "option_type",
        "optionType",
        "side",
        "action",
        "expiry",
        "probability",
        "confidence",
        "volume",
        "oi",
        "open_interest",
        "spread",
    ]
    out = {key: payload[key] for key in keys if key in payload and payload[key] is not None}
    for key in keys:
        if key not in out and key in metadata and metadata[key] is not None:
            out[key] = metadata[key]
    return out


def infer_status(event_type: str, payload: dict[str, Any]) -> str:
    explicit = payload.get("trace_status") or payload.get("status")
    if isinstance(explicit, str):
        upper = explicit.upper()
        if upper in {"START", "END", "PASS", "FAIL", "SKIPPED"}:
            return upper
    failed_tokens = ("REJECT", "BLOCK", "FAIL", "ERROR")
    if any(token in event_type for token in failed_tokens):
        return "FAIL"
    if "INVOKED" in event_type or "STARTED" in event_type or "PROGRESS" in event_type or "STAGE" in event_type:
        return "START"
    return "PASS"


def extract_reason(event_type: str, payload: dict[str, Any]) -> str:
    for key in ("reason", "message", "text", "error"):
        value = payload.get(key)
        if value not in (None, ""):
            return str(value)
    reasons = payload.get("reasons")
    if isinstance(reasons, list) and reasons:
        return "; ".join(str(item) for item in reasons)
    if reasons not in (None, ""):
        return str(reasons)
    return event_type.replace("_", " ").title()


def extract_latency_ms(payload: dict[str, Any]) -> float | None:
    metadata = payload.get("metadata") if isinstance(payload.get("metadata"), dict) else {}
    for key in ("latency_ms", "latencyMs", "duration_ms", "durationMs", "elapsed_ms", "elapsedMs"):
        value = payload.get(key, metadata.get(key))
        if value is None:
            continue
        try:
            return float(value)
        except (TypeError, ValueError):
            continue
    return None


class EngineTraceRecorder:
    """In-memory passive recorder for live production pipeline events."""

    def __init__(self, max_traces: int = MAX_TRACES, max_events: int = MAX_EVENTS) -> None:
        self.max_traces = max_traces
        self.max_events = max_events
        self._traces: OrderedDict[str, TraceState] = OrderedDict()
        self._key_to_trace_id: dict[str, str] = {}
        self._events: deque[TraceEvent] = deque(maxlen=max_events)
        self._subscriptions: dict[str, Callable[..., Any]] = {}
        self._stage_health: dict[str, dict[str, Any]] = defaultdict(
            lambda: {
                "events_processed": 0,
                "last_event_time": None,
                "latencies": [],
                "last_error": None,
                "restart_count": 0,
            }
        )
        self._started = False
        self._sequence = 0
        self._last_error: str | None = None

    def start(self) -> None:
        if self._started:
            return
        for event_type in OBSERVED_EVENTS:
            callback = self._make_callback(event_type)
            event_bus.subscribe(event_type, callback)
            self._subscriptions[event_type] = callback
        self._started = True
        logger.info("EngineTraceRecorder started with %d subscriptions", len(self._subscriptions))

    def stop(self) -> None:
        for event_type, callback in list(self._subscriptions.items()):
            try:
                event_bus.unsubscribe(event_type, callback)
            except Exception:
                logger.debug("Could not unsubscribe engine trace from %s", event_type)
        self._subscriptions.clear()
        self._started = False
        logger.info("EngineTraceRecorder stopped")

    def clear(self) -> None:
        self._traces.clear()
        self._key_to_trace_id.clear()
        self._events.clear()
        self._stage_health.clear()
        self._sequence = 0
        self._last_error = None

    def _make_callback(self, event_type: str) -> Callable[..., Any]:
        def _callback(payload: Any = None, **kwargs: Any) -> None:
            resolved = payload if payload is not None else kwargs
            try:
                self.record_event(event_type, resolved)
            except Exception as exc:  # pragma: no cover - defensive observer
                self._last_error = str(exc)
                logger.exception("Engine trace recorder failed for %s", event_type)

        return _callback

    def _next_trace_id(self) -> str:
        self._sequence += 1
        return f"{datetime.now(timezone.utc):%Y%m%d}-{self._sequence:06d}"

    def _resolve_trace(self, payload: dict[str, Any]) -> TraceState:
        explicit = extract_trace_id(payload)
        key = candidate_key(payload)
        trace_id = explicit or self._key_to_trace_id.get(key) or self._next_trace_id()
        self._key_to_trace_id[key] = trace_id
        trace = self._traces.get(trace_id)
        if trace is None:
            trace = TraceState(trace_id=trace_id, candidate_key=key, created_at=utc_timestamp())
            self._traces[trace_id] = trace
            while len(self._traces) > self.max_traces:
                _, removed = self._traces.popitem(last=False)
                self._key_to_trace_id.pop(removed.candidate_key, None)
        self._traces.move_to_end(trace_id)
        return trace

    def record_event(self, event_type: str, payload: Any = None) -> TraceEvent | None:
        if event_type not in EVENT_STAGE:
            return None
        data = _as_dict(payload)
        stage = str(data.get("trace_stage") or data.get("stage") or EVENT_STAGE[event_type])
        status = infer_status(event_type, data)
        reason = extract_reason(event_type, data)
        trace = self._resolve_trace(data)
        candidate = candidate_snapshot(data)
        if candidate:
            trace.candidate.update(candidate)

        stage_index = STAGE_ORDER.index(stage) if stage in STAGE_ORDER else -1
        failure_index = STAGE_ORDER.index(trace.first_failure_stage) if trace.first_failure_stage in STAGE_ORDER else None
        skipped_after_failure = (
            trace.first_failure_stage is not None
            and failure_index is not None
            and stage_index > failure_index
        )

        event = TraceEvent(
            trace_id=trace.trace_id,
            event_type=event_type,
            stage=stage,
            status="SKIPPED" if skipped_after_failure else status,
            reason=f"Downstream event after {trace.first_failure_stage}: {reason}" if skipped_after_failure else reason,
            symbol=str(data.get("symbol") or trace.candidate.get("symbol") or trace.candidate.get("underlying") or "UNKNOWN"),
            candidate=trace.candidate.copy(),
            latency_ms=extract_latency_ms(data),
            timestamp=utc_timestamp(),
            monotonic_time=time.monotonic(),
            skipped_after_failure=skipped_after_failure,
        )
        trace.events.append(event)
        self._events.append(event)

        if status == "FAIL" and trace.first_failure_stage is None:
            trace.first_failure_stage = stage
            trace.first_failure_reason = reason
        elif skipped_after_failure:
            trace.downstream_events_after_failure.append(
                {"event_type": event_type, "stage": stage, "timestamp": event.timestamp, "reason": event.reason}
            )

        health = self._stage_health[stage]
        health["events_processed"] += 1
        health["last_event_time"] = event.timestamp
        if event.latency_ms is not None:
            health["latencies"].append(event.latency_ms)
            if len(health["latencies"]) > 200:
                health["latencies"] = health["latencies"][-200:]
        return event

    def snapshot(self) -> dict[str, Any]:
        traces = [self._trace_to_dict(trace) for trace in self._traces.values()]
        return {
            "status": "RUNNING" if self._started else "STOPPED",
            "started": self._started,
            "subscriptions": sorted(self._subscriptions),
            "trace_count": len(self._traces),
            "event_count": len(self._events),
            "last_error": self._last_error,
            "stage_order": STAGE_ORDER,
            "service_health": self._service_health(),
            "traces": traces[-50:],
            "recent_events": [self._event_to_dict(event) for event in list(self._events)[-100:]],
            "missing_observability_gaps": self._missing_observability_gaps(),
        }

    def runtime_status(self) -> dict[str, Any]:
        market = market_session_status()
        traces = list(self._traces.values())
        active = traces[-1] if traces else None
        active_event = active.events[-1] if active and active.events else None
        last_completed = None
        for trace in reversed(traces):
            if any(event.event_type in {"POSITION_CLOSED", "ORDER_EXECUTED_EVENT", "EXECUTION_CREATED_EVENT"} for event in trace.events):
                last_completed = self._trace_to_dict(trace)
                break

        if market["status"] == "CLOSED" and active_event is None:
            stage_status = "WAITING_FOR_MARKET"
            reason = "Market Closed"
        elif active_event is None:
            stage_status = "WAITING_FOR_CANDIDATE"
            reason = "No live candidate observed"
        else:
            stage_status = active_event.status
            reason = active_event.reason

        return {
            "engine_running": self._started,
            "status": stage_status,
            "reason": reason,
            "market_status": market["status"],
            "current_candidate": active.candidate if active else None,
            "current_stage": active_event.stage if active_event else None,
            "stage_status": stage_status,
            "completed_stage_count": len({event.stage for event in active.events}) if active else 0,
            "active_trace_id": active.trace_id if active else None,
            "last_completed_trace": last_completed,
            "last_failure_reason": active.first_failure_reason if active else None,
            "latency": self._stage_latency_status(),
            "timestamp": utc_timestamp(),
        }

    def health_check(self) -> dict[str, Any]:
        return {
            "service": "engine_trace_recorder",
            "status": "RUNNING" if self._started else "STOPPED",
            "subscription_count": len(self._subscriptions),
            "trace_count": len(self._traces),
            "event_count": len(self._events),
            "last_error": self._last_error,
        }

    def _service_health(self) -> dict[str, dict[str, Any]]:
        health: dict[str, dict[str, Any]] = {}
        for stage in STAGE_ORDER:
            row = self._stage_health.get(stage, {})
            latencies = row.get("latencies") or []
            health[stage] = {
                "running": self._started,
                "last_event_time": row.get("last_event_time"),
                "events_processed": row.get("events_processed", 0),
                "average_latency_ms": round(sum(latencies) / len(latencies), 2) if latencies else None,
                "last_error": row.get("last_error"),
                "restart_count": row.get("restart_count", 0),
            }
        return health

    def _stage_latency_status(self) -> dict[str, dict[str, Any]]:
        latency: dict[str, dict[str, Any]] = {}
        for stage in STAGE_ORDER:
            row = self._stage_health.get(stage, {})
            latencies = row.get("latencies") or []
            execution_count = row.get("events_processed", 0)
            latency[stage] = {
                "status": "PASS" if execution_count else "WAITING",
                "last_latency_ms": latencies[-1] if latencies else None,
                "average_latency_ms": round(sum(latencies) / len(latencies), 2) if latencies else None,
                "maximum_latency_ms": round(max(latencies), 2) if latencies else None,
                "minimum_latency_ms": round(min(latencies), 2) if latencies else None,
                "execution_count": execution_count,
                "last_execution_time": row.get("last_event_time"),
            }
        return latency

    def _trace_to_dict(self, trace: TraceState) -> dict[str, Any]:
        observed_stages = {event.stage for event in trace.events}
        first_failure_index = (
            STAGE_ORDER.index(trace.first_failure_stage)
            if trace.first_failure_stage in STAGE_ORDER
            else None
        )
        skipped = []
        if first_failure_index is not None:
            skipped = [stage for stage in STAGE_ORDER[first_failure_index + 1 :] if stage not in observed_stages]
        return {
            "trace_id": trace.trace_id,
            "candidate_key": trace.candidate_key,
            "created_at": trace.created_at,
            "candidate": trace.candidate,
            "first_failure_stage": trace.first_failure_stage,
            "first_failure_reason": trace.first_failure_reason,
            "observed_stages": [stage for stage in STAGE_ORDER if stage in observed_stages],
            "downstream_skipped_stages": skipped,
            "downstream_events_after_failure": trace.downstream_events_after_failure,
            "events": [self._event_to_dict(event) for event in trace.events],
        }

    @staticmethod
    def _event_to_dict(event: TraceEvent) -> dict[str, Any]:
        return {
            "trace_id": event.trace_id,
            "event_type": event.event_type,
            "stage": event.stage,
            "status": event.status,
            "reason": event.reason,
            "symbol": event.symbol,
            "candidate": event.candidate,
            "latency_ms": event.latency_ms,
            "timestamp": event.timestamp,
            "skipped_after_failure": event.skipped_after_failure,
        }

    def _missing_observability_gaps(self) -> list[str]:
        gaps: list[str] = []
        if not self._started:
            gaps.append("Engine trace recorder is not running.")
        if not self._traces:
            gaps.append("No live candidate trace has been observed in this process.")
        for stage in ("Liquidity Check", "Adaptive Engine", "Dashboard V2"):
            if self._stage_health.get(stage, {}).get("events_processed", 0) == 0:
                gaps.append(f"No live event mapped to {stage}.")
        if not any(event.latency_ms is not None for event in self._events):
            gaps.append("No stage latency fields observed on live events.")
        return gaps


engine_trace_recorder = EngineTraceRecorder()


def market_session_status(now: datetime | None = None) -> dict[str, Any]:
    ist = ZoneInfo("Asia/Kolkata")
    current = now.astimezone(ist) if now else datetime.now(ist)
    market_open = current.replace(hour=9, minute=15, second=0, microsecond=0)
    market_close = current.replace(hour=15, minute=30, second=0, microsecond=0)
    is_weekday = current.weekday() < 5
    is_open = is_weekday and market_open <= current <= market_close

    try:
        from backend_v2.layer1_market.market_status_service import market_status_service

        market_state = market_status_service.get_market_status() or {}
        market_open_flag = market_state.get("market_open")
        if isinstance(market_open_flag, bool):
            is_open = market_open_flag
        elif isinstance(market_open_flag, str):
            is_open = market_open_flag.lower() in {"true", "1", "yes", "open"}
    except Exception:
        # Fall back to the calendar-only gate if the market-status service is unavailable.
        logger.exception("P3-1: suppressed exception in engine_trace.py:532 function=<module>")

    return {
        "status": "OPEN" if is_open else "CLOSED",
        "current_time": current.isoformat(),
        "next_scan": "09:15",
    }
