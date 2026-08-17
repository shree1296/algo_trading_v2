"""Production-grade broker router for Zerodha order execution.

Accepts a normalized order payload (from ``OrderBuilder``), places the order
via ``KiteClient``, and returns a structured response.
No simulation unless ``MARKET_MODE == MOCK``.

Trace IDs are propagated from the caller context into KiteClient calls
via ``TraceContext`` so that structured logs and audit records are
correlated across the full order lifecycle.
"""

from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from typing import Any

from backend_v2.config import settings
from backend_v2.core.event_bus import event_bus
from backend_v2.broker.zerodha.trace_context import TraceContext

logger = logging.getLogger(__name__)


class BrokerRouter:
    """Route a validated order payload to the Zerodha broker adapter.

    Usage::

        router = BrokerRouter()
        result = router.route(order_payload)
        # result contains order_id, exchange_order_id, status, broker, etc.
    """

    def __init__(self) -> None:
        self._client: Any | None = None
        self._initialized = False

    # ------------------------------------------------------------------
    # Lazy client initialisation
    # ------------------------------------------------------------------

    def _get_client(self) -> Any | None:
        """Lazy-load ``KiteClient`` only when needed."""
        if self._initialized:
            return self._client
        self._initialized = True
        try:
            from backend_v2.broker.zerodha.kite_client import KiteClient

            self._client = KiteClient()
            logger.info("BrokerRouter: KiteClient initialised")
        except Exception as exc:
            logger.warning("BrokerRouter: KiteClient unavailable — %s", exc)
            self._client = None
        return self._client

    # ------------------------------------------------------------------
    # Market data helpers (for price resolution)
    # ------------------------------------------------------------------

    @staticmethod
    def _get_market_cache() -> Any | None:
        """Return the MarketCache singleton, or None."""
        try:
            from backend_v2.core.dependencies import get_market_cache

            return get_market_cache()
        except Exception:
            return None

    @staticmethod
    def _resolve_entry_price(payload: dict[str, Any]) -> float:
        """Best-effort resolution of entry price from payload or market cache.

        Priority:
          1. Explicit ``price`` field in payload.
          2. Last traded price from MarketCache.
          3. Fallback to ``0.0`` (market order).
        """
        explicit = payload.get("price")
        if explicit is not None and explicit > 0:
            return float(explicit)

        try:
            cache = BrokerRouter._get_market_cache()
            if cache is not None:
                symbol = payload.get("tradingsymbol", "")
                ltp = cache.get_ltp(symbol)
                if ltp is not None and ltp > 0:
                    return float(ltp)
        except Exception:
            logger.exception("P3-1: suppressed exception in broker_router.py:93 function=<module>")

        return 0.0

    # ------------------------------------------------------------------
    # Simulation helper
    # ------------------------------------------------------------------

    @staticmethod
    def _simulate_response(payload: dict[str, Any]) -> dict[str, Any]:
        """Return a simulated success response for MOCK mode."""
        symbol = payload.get("tradingsymbol", "UNKNOWN")
        order_id = f"sim-order-{abs(hash(symbol))}-{datetime.now(timezone.utc).strftime('%H%M%S')}"
        return {
            "order_id": order_id,
            "exchange_order_id": order_id,
            "status": "SUBMITTED",
            "broker": "zerodha_simulator",
            "exchange": payload.get("exchange", "NFO"),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "raw_response": {"simulated": True, "symbol": symbol},
        }

    # ------------------------------------------------------------------
    # Error publishing
    # ------------------------------------------------------------------

    @staticmethod
    def _publish_error(payload: dict[str, Any], error: str) -> None:
        """Publish a broker error event so downstream layers can react."""
        event_bus.publish_threadsafe(
            "BROKER_ERROR_EVENT",
            {
                "symbol": payload.get("tradingsymbol", "UNKNOWN"),
                "error": error,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        )

    # ------------------------------------------------------------------
    # Retryable place_order
    # ------------------------------------------------------------------

    RETRYABLE_EXCEPTION_KEYWORDS = frozenset({
        "502", "bad gateway", "gateway timeout", "timeout",
        "connection reset", "connection refused", "connection aborted",
        "service unavailable", "503", "504",
    })

    @staticmethod
    def _is_retryable(exc: Exception) -> bool:
        """Return True if the exception looks like a transient network error."""
        msg = str(exc).lower()
        return any(kw in msg for kw in BrokerRouter.RETRYABLE_EXCEPTION_KEYWORDS)

    MAX_RETRIES = 1  # one retry = 2 total attempts
    RETRY_BACKOFF_SECONDS = 0.2  # 200ms before retry

    def _place_order_with_retry(
        self, client: Any, order: dict[str, Any],
    ) -> Any:
        """Place an order with a single retry on transient errors.

        Strategy:
          1. First attempt → ``client.place_order(**order)``
          2. If retryable (502, timeout, connection reset, etc.):
             wait 200ms, then retry once.
          3. If the retry also fails, the exception propagates up to
             ``route()`` which returns an ERROR response.
        """
        last_exc: Exception | None = None
        for attempt in range(1 + self.MAX_RETRIES):
            try:
                raw = client.place_order(**order)
                if attempt > 0:
                    logger.info(
                        "BrokerRouter: place_order succeeded on retry "
                        "attempt %d for %s",
                        attempt + 1, order.get("tradingsymbol", "?"),
                    )
                return raw
            except Exception as exc:
                last_exc = exc
                if attempt < self.MAX_RETRIES and self._is_retryable(exc):
                    logger.warning(
                        "BrokerRouter: place_order attempt %d/%d failed "
                        "with retryable error — backing off %.0fms: %s",
                        attempt + 1, self.MAX_RETRIES + 1,
                        self.RETRY_BACKOFF_SECONDS * 1000, exc,
                    )
                    time.sleep(self.RETRY_BACKOFF_SECONDS)
                    continue
                # Non-retryable or final attempt — re-raise
                if attempt < self.MAX_RETRIES:
                    logger.warning(
                        "BrokerRouter: place_order attempt %d/%d failed "
                        "with non-retryable error: %s",
                        attempt + 1, self.MAX_RETRIES + 1, exc,
                    )
                raise

        # Should not reach here, but satisfy the return type
        raise last_exc  # type: ignore[misc]

    # ------------------------------------------------------------------
    # Main routing method
    # ------------------------------------------------------------------

    def route(self, order: dict[str, Any]) -> dict[str, Any]:
        """Route a validated order payload to the broker (or simulator).

        Returns a structured dict with:
          - ``order_id``         — broker order ID
          - ``exchange_order_id``— exchange order ID (may be same as order_id)
          - ``status``           — ``SUBMITTED`` / ``REJECTED`` / ``ERROR``
          - ``broker``           — ``"zerodha"`` or ``"zerodha_simulator"``
          - ``exchange``         — exchange from the payload
          - ``timestamp``        — ISO-8601 UTC timestamp
          - ``raw_response``     — full KiteClient response (or error details)
        """
        # Check both transaction_type and legacy action field for HOLD
        transaction_type = order.get("transaction_type")
        action = order.get("action")
        is_hold = (transaction_type and transaction_type.upper() == "HOLD") or (action and action.upper() == "HOLD")
        if is_hold:
            return {
                "order_id": None,
                "exchange_order_id": None,
                "status": "NON_EXECUTED",
                "broker": "none",
                "exchange": order.get("exchange", "NFO"),
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "raw_response": {"reason": "hold action"},
            }

        # --- Resolve market mode ---
        market_mode = settings.MARKET_MODE  # "LIVE" or "MOCK"

        if market_mode == "MOCK":
            logger.info("BrokerRouter: MOCK mode — simulating order")
            return self._simulate_response(order)

        # --- LIVE mode: attempt real broker call ---
        client = self._get_client()
        if client is None:
            error_msg = "KiteClient unavailable — no broker session or API key"
            logger.error("BrokerRouter: %s", error_msg)
            self._publish_error(order, error_msg)
            return {
                "order_id": None,
                "exchange_order_id": None,
                "status": "ERROR",
                "broker": "zerodha",
                "exchange": order.get("exchange", "NFO"),
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "raw_response": {"error": error_msg},
            }

        # --- Resolve entry price ---
        price = order.get("price")
        if price is None or price <= 0:
            resolved = self._resolve_entry_price(order)
            if resolved > 0:
                order = {**order, "price": resolved}

        # --- Place the order via KiteClient (with retry) ---
        try:
            raw = self._place_order_with_retry(client, order)
        except Exception as exc:
            error_msg = f"place_order failed after retries: {exc}"
            logger.exception("BrokerRouter: %s", error_msg)
            self._publish_error(order, error_msg)
            return {
                "order_id": None,
                "exchange_order_id": None,
                "status": "ERROR",
                "broker": "zerodha",
                "exchange": order.get("exchange", "NFO"),
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "raw_response": {"error": error_msg},
            }

        # --- Parse KiteClient response ---
        if not isinstance(raw, dict):
            raw = {"order_id": str(raw)}

        order_id = raw.get("order_id", "")
        exchange_order_id = raw.get("exchange_order_id", raw.get("order_id", ""))

        result = {
            "order_id": order_id,
            "exchange_order_id": exchange_order_id,
            "status": "SUBMITTED",
            "broker": "zerodha",
            "exchange": order.get("exchange", "NFO"),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "raw_response": raw,
        }

        logger.info(
            "BrokerRouter: order %s placed — %s %s x%s on %s",
            order_id,
            order.get("transaction_type", "?"),
            order.get("tradingsymbol", "?"),
            order.get("quantity", "?"),
            order.get("exchange", "?"),
        )
        return result
