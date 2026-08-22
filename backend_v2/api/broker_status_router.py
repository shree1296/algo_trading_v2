from __future__ import annotations

import logging
logger = logging.getLogger(__name__)
"""Broker connection status endpoint for the dashboard.

Aggregates:

- Broker Connected (KiteConnect client initialised)
- Session Valid (access token not expired)
- Funds / Margins (available, used, total)
- Open Positions
- Today's Orders, Pending Orders, Rejected Orders
- Average Fill Time
- Broker Latency
- Last API Error
- Circuit Breaker metrics
- Rate Limiter metrics
"""


from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends

from backend_v2.broker.zerodha.session_manager import SessionManager
from backend_v2.broker.zerodha.kite_client import KiteClient
from backend_v2.broker.zerodha.circuit_breaker import CircuitBreaker
from backend_v2.broker.zerodha.rate_limiter import RateLimiter
from backend_v2.core.dependencies import get_broker_auth_service
from backend_v2.layer9_execution.position_manager import PositionManager
from backend_v2.services.broker_status_service import broker_status_service
from backend_v2.storage.order_repository import OrderRepository

router = APIRouter()

# Singleton — no DI container dependency
_position_manager = PositionManager()
_kite_client: KiteClient | None = None


def set_kite_client(client: KiteClient) -> None:
    """Register the global KiteClient instance so the status router can
    expose circuit breaker and rate limiter metrics."""
    global _kite_client
    _kite_client = client


# ------------------------------------------------------------------
# In-memory broker latency / error tracker
# ------------------------------------------------------------------

_last_api_error: str | None = None
_last_api_latency_ms: float = 0.0
_last_api_time: str = ""


def record_broker_error(error: str) -> None:
    """Called by KiteClient wrappers when an API call fails."""
    global _last_api_error, _last_api_time
    _last_api_error = error
    _last_api_time = datetime.now(timezone.utc).isoformat()


def record_broker_latency(latency_ms: float) -> None:
    """Called by KiteClient wrappers after a successful API call."""
    global _last_api_latency_ms, _last_api_time
    _last_api_latency_ms = latency_ms
    _last_api_time = datetime.now(timezone.utc).isoformat()


# ------------------------------------------------------------------
# Observability helpers
# ------------------------------------------------------------------


def _get_circuit_breaker_metrics() -> dict[str, Any]:
    """Return circuit breaker metrics or a fallback."""
    if _kite_client is None:
        return {"status": "UNAVAILABLE", "reason": "KiteClient not initialised"}
    try:
        return _kite_client.circuit_breaker.get_metrics()
    except Exception as exc:
        return {"status": "ERROR", "error": str(exc)}


def _get_rate_limiter_metrics() -> dict[str, Any]:
    """Return rate limiter metrics or a fallback."""
    if _kite_client is None:
        return {"status": "UNAVAILABLE", "reason": "KiteClient not initialised"}
    try:
        return _kite_client.rate_limiter.get_metrics()
    except Exception as exc:
        return {"status": "ERROR", "error": str(exc)}


# ------------------------------------------------------------------
# Status endpoint
# ------------------------------------------------------------------


@router.get("/broker/connection-status")
def broker_connection_status(
    broker_service: Any = Depends(get_broker_auth_service),
    order_repository: OrderRepository = Depends(lambda: OrderRepository()),
) -> dict[str, Any]:
    """Return a comprehensive broker connection status payload."""
    now = datetime.now(timezone.utc)

    # --- Broker Connected ---
    broker_connected = False
    broker_status = "DISCONNECTED"
    try:
        status_payload = broker_service.get_status()
        if isinstance(status_payload, dict):
            broker_connected = bool(
                status_payload.get("connected")
                or status_payload.get("logged_in", False)
            )
            broker_status = status_payload.get(
                "status", "CONNECTED" if broker_connected else "AUTH_REQUIRED"
            )
    except Exception:
        broker_connected = False
        broker_status = "ERROR"

    # --- Session Valid ---
    session_valid = SessionManager.is_session_valid()
    session_info = SessionManager.get_expiry_info() if session_valid else {}

    # --- Margins ---
    funds: dict[str, Any] = {"available": None, "used": None, "total": None}
    try:
        margins = broker_service.get_margins()
        if isinstance(margins, dict):
            funds = {
                "available": margins.get("available", {}).get("cash")
                if isinstance(margins.get("available"), dict)
                else margins.get("net", None),
                "used": margins.get("used", {}).get("margin_used")
                if isinstance(margins.get("used"), dict)
                else None,
                "total": margins.get("total", None),
            }
    except Exception:
        logger.exception("P3-1: suppressed exception in broker_status_router.py:145 function=<module>")

    # --- Open Positions ---
    open_positions: list[dict[str, Any]] = []
    open_symbols = _position_manager.get_open_symbols()
    for sym in open_symbols:
        pos = _position_manager.get_position(sym)
        if pos:
            open_positions.append(
                {
                    "symbol": sym,
                    "quantity": pos.get("quantity", 0),
                    "entry_price": pos.get("entry_price", 0.0),
                    "average_price": pos.get("average_price", 0.0),
                    "pnl": pos.get("pnl", 0.0),
                    "product": pos.get("product", ""),
                }
            )

    # --- Orders (today's, pending, rejected) ---
    try:
        all_orders = order_repository.list_all()
    except Exception:
        all_orders = []

    today_prefix = now.strftime("%Y-%m-%d")
    today_orders = [
        o
        for o in all_orders
        if (o.get("created_at") or "").startswith(today_prefix)
        or (o.get("timestamp") or "").startswith(today_prefix)
    ]
    pending_orders = [o for o in all_orders if str(o.get("status", "")).upper() in ("PENDING", "SUBMITTED")]
    rejected_orders = [o for o in all_orders if str(o.get("status", "")).upper() == "REJECTED"]
    total_orders = len(all_orders)
    sell_orders = [o for o in all_orders if str(o.get("transaction_type", "")).upper() == "SELL"]
    sell_count = len(sell_orders)
    # Execution health: ratio of filled vs total orders
    filled_orders = [o for o in all_orders if str(o.get("status", "")).upper() in ("COMPLETE", "COMPLETED", "FILLED")]
    execution_health = round((len(filled_orders) / max(len(all_orders), 1)) * 100, 1) if all_orders else None

    # --- Average Fill Time ---
    avg_fill_ms: float | None = None
    fill_times: list[float] = []
    for o in all_orders:
        created = o.get("created_at")
        filled = o.get("filled_at")
        if created and filled and str(o.get("status", "")).upper() == "COMPLETE":
            try:
                t0 = datetime.fromisoformat(created)
                t1 = datetime.fromisoformat(filled)
                fill_times.append((t1 - t0).total_seconds() * 1000)
            except (ValueError, TypeError):
                pass
    if fill_times:
        avg_fill_ms = round(sum(fill_times) / len(fill_times), 1)

    # --- Circuit breaker & rate limiter ---
    circuit_breaker_metrics = _get_circuit_breaker_metrics()
    rate_limiter_metrics = _get_rate_limiter_metrics()

    return {
        "broker": {
            "connected": broker_connected,
            "status": broker_status,
            "provider": "zerodha",
        },
        "session": {
            "valid": session_valid,
            "expires_at": session_info.get("expires_at"),
            "remaining_seconds": session_info.get("remaining_seconds"),
        },
        "funds": funds,
        "positions": {
            "open_count": len(open_positions),
            "items": open_positions,
        },
        "orders": {
            "today_count": len(today_orders),
            "pending_count": len(pending_orders),
            "rejected_count": len(rejected_orders),
            "total_count": total_orders,
            "sell_count": sell_count,
            "execution_health": execution_health,
            "items": {
                "today": [
                    {"order_id": o.get("order_id"), "symbol": o.get("symbol"),
                     "status": o.get("status"), "quantity": o.get("quantity")}
                    for o in today_orders[:20]
                ],
                "pending": [
                    {"order_id": o.get("order_id"), "symbol": o.get("symbol"),
                     "status": o.get("status"), "quantity": o.get("quantity")}
                    for o in pending_orders[:20]
                ],
                "rejected": [
                    {"order_id": o.get("order_id"), "symbol": o.get("symbol"),
                     "status": o.get("status"),
                     "rejection_reason": o.get("rejection_reason", "")}
                    for o in rejected_orders[:20]
                ],
            },
        },
        "performance": {
            "average_fill_time_ms": avg_fill_ms,
            "last_api_latency_ms": _last_api_latency_ms or None,
            "last_api_time": _last_api_time or None,
        },
        "errors": {
            "last_error": _last_api_error,
            "last_error_time": _last_api_time if _last_api_error else None,
        },
        "protection": {
            "circuit_breaker": circuit_breaker_metrics,
            "rate_limiter": rate_limiter_metrics,
        },
        "timestamp": now.isoformat(),
    }
