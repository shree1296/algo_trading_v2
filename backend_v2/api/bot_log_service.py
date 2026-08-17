"""BotLogService — bridges EventBus events to WebSocket clients.

This service subscribes to ALL relevant EventBus events across every layer,
normalizes them into a standardized schema, maintains a 500-event ring buffer
for replay, and pushes events to connected WebSocket clients.

CRITICAL RULE:
  BotLogService NEVER invents data. It does NOT calculate EMA, PCR,
  probability, signals, or any trading metric. It only relays events
  that were already produced by the respective layer engines.
"""

from __future__ import annotations

import asyncio
import logging
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Callable

from fastapi import WebSocket

from backend_v2.core.event_bus import event_bus
from backend_v2.core.event_presentation import format_event_message
from backend_v2.core.bot_log_events import (
    LEVEL_INFO,
    LEVEL_SUCCESS,
    LEVEL_WARNING,
    LEVEL_ERROR,
    SYSTEM_HEARTBEAT,
    LAYER_SYSTEM,
)

logger = logging.getLogger(__name__)

# Maximum events retained in the ring buffer for replay
MAX_RING_BUFFER_SIZE = 500

# Heartbeat interval in seconds
HEARTBEAT_INTERVAL = 5.0


def _payload_value(payload: dict[str, Any], *keys: str) -> Any:
    metadata = payload.get("metadata") if isinstance(payload.get("metadata"), dict) else {}
    for key in keys:
        if key in payload and payload[key] not in (None, ""):
            return payload[key]
        if key in metadata and metadata[key] not in (None, ""):
            return metadata[key]
    return None


def _format_reason(payload: dict[str, Any]) -> str:
    reasons = _payload_value(payload, "reasons", "reason", "error")
    if isinstance(reasons, list):
        return "; ".join(str(item) for item in reasons if item not in (None, ""))
    return str(reasons) if reasons not in (None, "") else ""


def _business_message(event_type: str, payload: dict[str, Any]) -> str:
    return format_event_message(event_type, payload)


def _legacy_business_message(event_type: str, payload: dict[str, Any]) -> str:
    symbol = str(_payload_value(payload, "symbol", "underlying") or "").strip()
    suffix = f" for {symbol}" if symbol and symbol != "—" else ""
    reason = _format_reason(payload)
    probability = _payload_value(payload, "probability", "score")
    confidence = _payload_value(payload, "confidence", "strength")

    if event_type == "TICK_UPDATE_EVENT":
        return f"Market tick received{suffix}"
    if event_type in {"MARKET_CONNECTED", "WEBSOCKET_CONNECTED"}:
        return "Market data connection established"
    if event_type == "MARKET_OPEN":
        return "Market session opened"
    if event_type == "MARKET_CLOSE":
        return "Market session closed"
    if event_type == "OPTION_CHAIN_UPDATED_EVENT":
        return f"Option chain updated{suffix}"
    if event_type == "SCANNER_CANDIDATE_EVENT":
        return f"Scanner candidate found{suffix}"
    if event_type in {"SCANNER_PROGRESS_EVENT", "SCANNER_STAGE_EVENT"}:
        stage = _payload_value(payload, "scanner_stage", "stage")
        return f"Scanner running{f' - {stage}' if stage else suffix}"
    if event_type == "SCANNER_REJECT_EVENT":
        return f"Scanner rejected candidate{suffix}{f': {reason}' if reason else ''}"
    if event_type == "FEATURE_VECTOR_UPDATED_EVENT":
        return f"Feature vector computed{suffix}"
    if event_type == "PROBABILITY_UPDATED_EVENT":
        parts = [f"Probability Engine scored candidate{suffix}"]
        if probability is not None:
            parts.append(f"probability={probability}")
        if confidence is not None:
            parts.append(f"confidence={confidence}")
        return " | ".join(parts)
    if event_type == "PROBABILITY_ENGINE_FAILED":
        return f"Probability Engine failed{suffix}{f': {reason}' if reason else ''}"
    if event_type == "SIGNAL_GENERATED_EVENT":
        action = _payload_value(payload, "action", "signal")
        return f"Brain Engine decision{suffix}{f': {action}' if action else ''}"
    if event_type == "RISK_ENGINE_INVOKED":
        return f"Risk Engine started{suffix}"
    if event_type == "RISK_APPROVED_EVENT":
        return f"Risk Engine approved{suffix}"
    if event_type == "RISK_BLOCKED_EVENT":
        return f"Risk Engine blocked{suffix}{f': {reason}' if reason else ''}"
    if event_type == "AUTO_TRADING_BLOCKED_EVENT":
        return f"Adaptive/auto trading blocked{suffix}{f': {reason}' if reason else ''}"
    if event_type == "AUTO_TRADING_APPROVED_EVENT":
        return f"Adaptive/auto trading approved{suffix}"
    if event_type == "ORDER_BUILD_STARTED":
        return f"Order Manager started building order{suffix}"
    if event_type == "ORDER_VALIDATED":
        return f"Order Manager validated order{suffix}"
    if event_type == "ORDER_SUBMITTED":
        return f"Broker order submitted{suffix}"
    if event_type == "ORDER_REJECTED":
        return f"Broker rejected order{suffix}{f': {reason}' if reason else ''}"
    if event_type == "EXECUTION_CREATED_EVENT":
        return f"Execution created{suffix}"
    if event_type == "ORDER_EXECUTED_EVENT":
        return f"Broker execution received{suffix}"
    if event_type == "POSITION_OPENED":
        return f"Position opened{suffix}"
    if event_type == "POSITION_CLOSED":
        return f"Position closed{suffix}{f': {reason}' if reason else ''}"
    if event_type == "TRADE_RECORDED":
        return f"Trade journal recorded completed trade{suffix}"
    if event_type == "EDGE_RECALCULATED":
        return f"Winning Edge recalculated from completed trade{suffix}"
    return event_type.replace("_", " ").title()


def _extract_trace_id(payload: dict[str, Any]) -> str | None:
    trace_id = _payload_value(payload, "trace_id", "traceId", "candidate_id", "signal_id")
    return str(trace_id) if trace_id not in (None, "") else None


def _normalize_event(event_type: str, payload: Any) -> dict[str, Any] | None:
    """Normalize an EventBus event into the standardized BotLog schema.

    Returns None if the event should be skipped (e.g., non-dict payloads
    that cannot be meaningfully displayed).
    """
    if payload is None:
        return None

    # Extract fields from payload (dict or object)
    if isinstance(payload, dict):
        symbol = payload.get("symbol", "—")
        message = payload.get("message") or payload.get("text")
        metadata = payload.get("metadata") or {}
        level = payload.get("level", LEVEL_INFO)
        stage = payload.get("stage", "")
        layer = payload.get("layer", "")
    else:
        symbol = getattr(payload, "symbol", "—")
        message = getattr(payload, "message", None)
        metadata = getattr(payload, "metadata", {}) or {}
        level = getattr(payload, "level", LEVEL_INFO)
        stage = getattr(payload, "stage", "")
        layer = getattr(payload, "layer", "")

    payload_dict = payload if isinstance(payload, dict) else {}
    if not message:
        message = _business_message(event_type, payload_dict)

    if not isinstance(message, str):
        message = str(message)

    if isinstance(metadata, dict):
        # Bot-log is the dashboard's primary stream. Preserve selected top-level
        # event fields here so UI consumers do not lose canonical identity when
        # events carry instrument/scanner/probability data outside metadata.
        for key in (
            "instrument",
            "scanner",
            "score",
            "scanner_score",
            "rank",
            "rank_score",
            "composite_score",
            "probability",
            "win_probability",
            "loss_probability",
            "confidence",
            "brain_score",
            "action",
            "strength",
            "strength_label",
            "ltp",
            "oi",
            "trend",
            "strategy",
            "pattern",
            "regime",
            "approved",
            "rejected",
            "rejection",
            "liquidity_checks",
            "risk_latency_ms",
            "latency_ms",
        ):
            if key in payload_dict and key not in metadata:
                metadata = {**metadata, key: payload_dict.get(key)}
        trace_id = _extract_trace_id(payload_dict)
        if trace_id and "trace_id" not in metadata:
            metadata = {**metadata, "trace_id": trace_id}

    return {
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.") + f"{datetime.now(timezone.utc).microsecond // 1000:03d}Z",
        "layer": str(layer),
        "stage": str(stage),
        "event": event_type,
        "symbol": str(symbol),
        "message": message,
        "level": str(level),
        "metadata": metadata if isinstance(metadata, dict) else {},
    }


class BotLogService:
    """Bridge between EventBus and WebSocket clients for bot run log.

    - Subscribes to all relevant EventBus events
    - Maintains a 500-event ring buffer for replay on connect
    - Pushes normalized events to all connected WebSocket clients
    - Emits SYSTEM_HEARTBEAT every 5 seconds
    """

    def __init__(self) -> None:
        self._ring_buffer: list[dict[str, Any]] = []
        self._max_size = MAX_RING_BUFFER_SIZE
        self._connections: set[WebSocket] = set()
        self._subscriptions: dict[str, Callable[..., Any]] = {}
        self._send_locks: dict[WebSocket, asyncio.Lock] = {}
        self._heartbeat_task: asyncio.Task[None] | None = None
        self._lock = asyncio.Lock()
        self._started = False

    # ──────────────────────────────────────────────
    # Ring buffer
    # ──────────────────────────────────────────────

    def _append_event(self, event: dict[str, Any]) -> None:
        """Append event to ring buffer, evicting oldest if at capacity."""
        self._ring_buffer.append(event)
        if len(self._ring_buffer) > self._max_size:
            self._ring_buffer.pop(0)

    def get_recent_events(self, count: int = MAX_RING_BUFFER_SIZE) -> list[dict[str, Any]]:
        """Return the last N events from the ring buffer for replay."""
        return list(self._ring_buffer[-count:])

    # ──────────────────────────────────────────────
    # WebSocket connection management
    # ──────────────────────────────────────────────

    async def handle_connection(self, websocket: WebSocket) -> None:
        """Accept a WebSocket, send replay buffer, then stream live events."""
        await websocket.accept()
        self._connections.add(websocket)

        try:
            # Send replay buffer on connect
            replay = self.get_recent_events()
            if replay:
                await self._send_json(websocket, {
                    "type": "replay",
                    "events": replay,
                })

            # Stream live events
            while True:
                try:
                    data = await asyncio.wait_for(websocket.receive_text(), timeout=30.0)
                    # Client-sent messages are ignored (one-way stream)
                    if data == "ping":
                        await self._send_json(websocket, {"type": "pong"})
                except asyncio.TimeoutError:
                    continue
        except Exception:
            logger.debug("WebSocket client disconnected")
        finally:
            self._connections.discard(websocket)

    async def _broadcast_event(self, event: dict[str, Any]) -> None:
        """Push a normalized event to all connected WebSocket clients."""
        if not self._connections:
            return
        disconnected: set[WebSocket] = set()
        for ws in self._connections:
            try:
                await self._send_json(ws, {
                    "type": "event",
                    "data": event,
                })
            except Exception:
                disconnected.add(ws)
        # Clean up disconnected clients
        self._connections -= disconnected

    def _schedule_broadcast(self, event: dict[str, Any]) -> None:
        """Schedule a broadcast from either the event loop or a worker thread."""
        loop = event_bus.get_loop()
        if loop is not None and loop.is_running():
            asyncio.run_coroutine_threadsafe(self._broadcast_event(event), loop)
            return

        try:
            running_loop = asyncio.get_running_loop()
        except RuntimeError:
            return

        running_loop.create_task(self._broadcast_event(event))

    def _get_send_lock(self, websocket: WebSocket) -> asyncio.Lock:
        lock = self._send_locks.get(websocket)
        if lock is None:
            lock = asyncio.Lock()
            self._send_locks[websocket] = lock
        return lock

    async def _send_json(self, websocket: WebSocket, payload: dict[str, Any]) -> None:
        async with self._get_send_lock(websocket):
            await websocket.send_json(payload)

    # ──────────────────────────────────────────────
    # EventBus subscription
    # ──────────────────────────────────────────────

    def _make_callback(self, event_type: str, stage: str, layer: str) -> Callable[..., Any]:
        """Create a callback that normalizes events for a given event_type."""

        def _callback(payload: Any = None, **kwargs: Any) -> None:
            resolved_payload = payload if payload is not None else kwargs
            normalized = _normalize_event(event_type, resolved_payload)
            if normalized is None:
                return
            # Override layer/stage if not set by the payload
            if not normalized["layer"]:
                normalized["layer"] = layer
            if not normalized["stage"]:
                normalized["stage"] = stage
            self._append_event(normalized)
            self._schedule_broadcast(normalized)

        return _callback

    def _subscribe(self) -> None:
        """Subscribe to all relevant EventBus events."""
        from backend_v2.core.bot_log_events import (
            # Market
            TICK_UPDATE_EVENT,
            MARKET_CONNECTED, WEBSOCKET_CONNECTED, MARKET_OPEN, MARKET_CLOSE,
            # Option Chain
            OPTION_CHAIN_UPDATED_EVENT,
            # Scanner
            SCANNER_CANDIDATE_EVENT, SCANNER_PROGRESS_EVENT, SCANNER_STAGE_EVENT, SCANNER_REJECT_EVENT,
            # Features
            FEATURE_VECTOR_UPDATED_EVENT,
            # Probability
            PROBABILITY_UPDATED_EVENT, PROBABILITY_ENGINE_FAILED,
            # Signal
            SIGNAL_GENERATED_EVENT,
            # Risk
            RISK_ENGINE_INVOKED, RISK_APPROVED_EVENT, RISK_BLOCKED_EVENT,
            # Auto trading
            AUTO_TRADING_APPROVED_EVENT, AUTO_TRADING_BLOCKED_EVENT,
            # Execution
            ORDER_BUILD_STARTED, ORDER_VALIDATED, ORDER_SUBMITTED, ORDER_REJECTED,
            EXECUTION_CREATED_EVENT, ORDER_EXECUTED_EVENT, POSITION_OPENED,
            # Position
            POSITION_CLOSED, TRADE_RECORDED, EDGE_RECALCULATED,
            LAYER_MARKET, LAYER_SCANNER, LAYER_FEATURES, LAYER_PROBABILITY,
            LAYER_BRAIN, LAYER_RISK, LAYER_EXECUTION, LAYER_SYSTEM,
        )

        # Map of event_type -> (stage_name, layer_id)
        event_map: dict[str, tuple[str, str]] = {
            # Market lifecycle
            MARKET_CONNECTED: ("Market Connection", LAYER_MARKET),
            WEBSOCKET_CONNECTED: ("WebSocket", LAYER_MARKET),
            MARKET_OPEN: ("Market Hours", LAYER_MARKET),
            MARKET_CLOSE: ("Market Hours", LAYER_MARKET),
            TICK_UPDATE_EVENT: ("Market Feed", LAYER_MARKET),
            # Option Chain
            OPTION_CHAIN_UPDATED_EVENT: ("Option Chain", LAYER_SCANNER),
            # Scanner
            SCANNER_CANDIDATE_EVENT: ("Scanner", LAYER_SCANNER),
            SCANNER_PROGRESS_EVENT: ("Scanner", LAYER_SCANNER),
            SCANNER_STAGE_EVENT: ("Scanner", LAYER_SCANNER),
            SCANNER_REJECT_EVENT: ("Scanner", LAYER_SCANNER),
            # Features
            FEATURE_VECTOR_UPDATED_EVENT: ("Feature Engineering", LAYER_FEATURES),
            # Probability
            PROBABILITY_UPDATED_EVENT: ("Probability Engine", LAYER_PROBABILITY),
            PROBABILITY_ENGINE_FAILED: ("Probability Engine", LAYER_PROBABILITY),
            # Signal
            SIGNAL_GENERATED_EVENT: ("Brain Engine", LAYER_BRAIN),
            # Risk
            RISK_ENGINE_INVOKED: ("Risk Engine", LAYER_RISK),
            RISK_APPROVED_EVENT: ("Risk Engine", LAYER_RISK),
            RISK_BLOCKED_EVENT: ("Risk Engine", LAYER_RISK),
            # Auto Trading
            AUTO_TRADING_APPROVED_EVENT: ("Auto Trading", LAYER_EXECUTION),
            AUTO_TRADING_BLOCKED_EVENT: ("Auto Trading", LAYER_EXECUTION),
            # Execution
            ORDER_BUILD_STARTED: ("Order Manager", LAYER_EXECUTION),
            ORDER_VALIDATED: ("Order Manager", LAYER_EXECUTION),
            ORDER_SUBMITTED: ("Broker", LAYER_EXECUTION),
            ORDER_REJECTED: ("Broker", LAYER_EXECUTION),
            EXECUTION_CREATED_EVENT: ("Execution", LAYER_EXECUTION),
            ORDER_EXECUTED_EVENT: ("Execution", LAYER_EXECUTION),
            # Position
            POSITION_OPENED: ("Position", LAYER_EXECUTION),
            POSITION_CLOSED: ("Position", LAYER_EXECUTION),
            TRADE_RECORDED: ("Trade Journal", LAYER_EXECUTION),
            EDGE_RECALCULATED: ("Winning Edge", LAYER_EXECUTION),
        }

        for event_type, (stage, layer) in event_map.items():
            callback = self._make_callback(event_type, stage, layer)
            event_bus.subscribe(event_type, callback)
            self._subscriptions[event_type] = callback
            logger.debug("BotLogService subscribed to %s", event_type)

    # ──────────────────────────────────────────────
    # Heartbeat
    # ──────────────────────────────────────────────

    async def _heartbeat_loop(self) -> None:
        """Emit a SYSTEM_HEARTBEAT event every 5 seconds."""
        while True:
            await asyncio.sleep(HEARTBEAT_INTERVAL)
            heartbeat_event = {
                "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.") + f"{datetime.now(timezone.utc).microsecond // 1000:03d}Z",
                "layer": LAYER_SYSTEM,
                "stage": "System",
                "event": SYSTEM_HEARTBEAT,
                "symbol": "—",
                "message": "Heartbeat — backend alive",
                "level": LEVEL_INFO,
                "metadata": {
                    "connections": len(self._connections),
                    "buffer_size": len(self._ring_buffer),
                },
            }
            self._append_event(heartbeat_event)
            await self._broadcast_event(heartbeat_event)

    # ──────────────────────────────────────────────
    # Lifecycle
    # ──────────────────────────────────────────────

    def start(self) -> None:
        """Start the BotLogService: subscribe to events and start heartbeat."""
        if self._started:
            return
        self._subscribe()
        # Start heartbeat in the running event loop
        try:
            loop = asyncio.get_running_loop()
            self._heartbeat_task = loop.create_task(self._heartbeat_loop())
        except RuntimeError:
            pass
        self._started = True
        logger.info("✅ BotLogService started — subscribed to %d event types", len(self._subscriptions))

    def stop(self) -> None:
        """Stop the BotLogService: unsubscribe and cancel heartbeat."""
        for event_type, callback in self._subscriptions.items():
            try:
                event_bus.unsubscribe(event_type, callback)
            except Exception:
                logger.exception("P3-1: suppressed exception in bot_log_service.py:476 function=<module>")
        self._subscriptions.clear()

        if self._heartbeat_task is not None:
            self._heartbeat_task.cancel()
            self._heartbeat_task = None

        # Close all WebSocket connections
        for ws in list(self._connections):
            try:
                ws.close(code=1001)
            except Exception:
                logger.exception("P3-1: suppressed exception in bot_log_service.py:488 function=<module>")
        self._connections.clear()
        self._ring_buffer.clear()
        self._started = False
        logger.info("✅ BotLogService stopped")


# Singleton instance
bot_log_service = BotLogService()
