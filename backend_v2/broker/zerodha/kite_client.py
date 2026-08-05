"""Production-grade Zerodha Kite client adapter.

Wraps KiteConnect API calls with structured error handling,
request/response logging, trace context propagation, execution
audit trail, retry policy, error mapping, order deduplication,
circuit breaker, rate limiter, and normalized return values.

The call chain inside ``_call()`` is:

  1. TraceContext — ensure a trace ID is active for correlation
  2. RateLimiter.check()  — token-bucket rate limit per method
  3. CircuitBreaker.allow() — reject if circuit is OPEN
  4. RetryPolicy.execute() — retry with exponential backoff + timeout
  5. Kite API round-trip with timing
  6. structured_logger — JSON logging of method entry/exit
  7. execution_audit — persists every call result for post-hoc analysis
  8. Record success/failure on CircuitBreaker
  9. Normalize & return (or raise KiteClientError via error_mapper)

Uses :meth:`SessionManager.refresh_session_if_required` to ensure an
expired token is never loaded — the caller must re-authenticate via
the OAuth flow.
"""

from __future__ import annotations

import time
from typing import Any

from backend_v2.broker.zerodha.session_manager import SessionManager
from backend_v2.broker.zerodha.trace_context import TraceContext
from backend_v2.broker.zerodha.structured_logger import get_broker_logger
from backend_v2.broker.zerodha import execution_audit
from backend_v2.broker.zerodha.retry_policy import RetryPolicy, MaxRetriesExceededError
from backend_v2.broker.zerodha.error_mapper import map_exception, BrokerError
from backend_v2.broker.zerodha.order_deduplicator import OrderDeduplicator
from backend_v2.broker.zerodha.circuit_breaker import CircuitBreaker
from backend_v2.broker.zerodha.rate_limiter import RateLimiter, RateLimitExceeded
from backend_v2.config import settings

logger = get_broker_logger()


class KiteClientError(Exception):
    """Base exception for KiteClient wrapper failures."""

    def __init__(self, message: str, original: Exception | None = None) -> None:
        self.original = original
        super().__init__(message)


class KiteClientAuthError(KiteClientError):
    """Raised when kiteconnect package or API key is missing."""


class KiteClient:
    """Thin, production-safe wrapper around KiteConnect.

    Every public method:
      - Delegates to the underlying KiteConnect instance.
      - Catches Kite exceptions by type and re-raises as KiteClientError
        with a structured payload.
      - Logs the request context and response summary via structured logger.
      - Records every call to the execution audit trail.
      - Applies retry policy (exponential backoff + timeout) on ``_call()``.
      - Checks circuit breaker before allowing requests.
      - Rate-limits per method via token bucket.
      - Checks order deduplication in ``place_order()``.
      - Returns normalized dicts / lists for consistency.
    """

    def __init__(self) -> None:
        self.kite: Any = None
        self.retry_policy = RetryPolicy(max_retries=3, base_delay=0.5, timeout=30.0)
        self.deduplicator = OrderDeduplicator(window_seconds=5)
        self.rate_limiter = RateLimiter()
        self.circuit_breaker = CircuitBreaker(
            failure_threshold=5,
            recovery_timeout=30.0,
            half_open_max_successes=2,
            method="kite_client",
        )
        try:
            from kiteconnect import KiteConnect
        except ImportError as exc:
            raise KiteClientAuthError(
                "kiteconnect package is not installed",
                original=exc,
            ) from exc
        if not settings.KITE_API_KEY:
            raise KiteClientAuthError(
                "KITE_API_KEY environment variable is not configured",
            )
        self.kite = KiteConnect(api_key=settings.KITE_API_KEY)
        if SessionManager.refresh_session_if_required():
            access_token = SessionManager.get_access_token()
            if access_token:
                self.kite.set_access_token(access_token)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _raise_on_kite_error(exc: Exception, context: str) -> None:
        """Map KiteConnect exceptions to KiteClientError with diagnostic info."""
        from kiteconnect.exceptions import (
            TokenException,
            NetworkException,
            InputException,
            OrderException,
            PermissionException,
            DataException,
            GeneralException,
        )

        if isinstance(exc, TokenException):
            raise KiteClientError(
                f"{context}: TokenException — {exc}", original=exc,
            ) from exc
        if isinstance(exc, NetworkException):
            raise KiteClientError(
                f"{context}: NetworkException — {exc}", original=exc,
            ) from exc
        if isinstance(exc, InputException):
            raise KiteClientError(
                f"{context}: InputException — {exc}", original=exc,
            ) from exc
        if isinstance(exc, OrderException):
            raise KiteClientError(
                f"{context}: OrderException — {exc}", original=exc,
            ) from exc
        if isinstance(exc, PermissionException):
            raise KiteClientError(
                f"{context}: PermissionException — {exc}", original=exc,
            ) from exc
        if isinstance(exc, DataException):
            raise KiteClientError(
                f"{context}: DataException — {exc}", original=exc,
            ) from exc
        if isinstance(exc, GeneralException):
            raise KiteClientError(
                f"{context}: GeneralException — {exc}", original=exc,
            ) from exc
        raise KiteClientError(
            f"{context}: {type(exc).__name__} — {exc}", original=exc,
        ) from exc

    def _assert_authenticated(self) -> None:
        """Raise ``KiteClientError`` if the client cannot authenticate.

        Checks:
          1. ``self.kite`` is not None.
          2. An access token is set.
          3. The stored session is not expired.

        Must be called before every broker API round-trip.
        """
        if self.kite is None:
            raise KiteClientError(
                "KiteConnect client was never initialised — KITE_API_KEY missing?"
            )
        token = getattr(self.kite, "access_token", None) or getattr(self.kite, "token", None)
        if not token:
            raise KiteClientError(
                "No access token set.  Authenticate via the OAuth flow before "
                "placing orders in LIVE mode.  "
                "Use GET /api/v1/zerodha/login-url to obtain a login URL, "
                "complete the OAuth redirect, then call "
                "GET /api/v1/zerodha/callback?request_token=<token>."
            )
        if not SessionManager.is_session_valid():
            raise KiteClientError(
                "Access token is present but the stored session has expired.  "
                "Re-authenticate via the OAuth flow."
            )

    def _call_raw(self, method_name: str, *args: Any, **kwargs: Any) -> Any:
        """Low-level KiteConnect call with trace context, timing, logging, and audit.

        Pre-flight authentication check guarantees the token is valid
        before any broker API call reaches the network.
        """
        self._assert_authenticated()
        method = getattr(self.kite, method_name, None)
        if method is None:
            raise KiteClientError(f"KiteConnect has no method '{method_name}'")

        trace_id = TraceContext.get()
        if not trace_id:
            trace_id = TraceContext.set()

        start = time.monotonic()
        status = "SUCCESS"
        error_msg: str | None = None
        result: Any = None

        try:
            result = method(*args, **kwargs)
        except Exception as exc:
            status = "ERROR"
            error_msg = f"{type(exc).__name__}: {exc}"
            latency_ms = (time.monotonic() - start) * 1000.0
            extra = {
                "service": "KiteClient",
                "method": method_name,
                "latency_ms": round(latency_ms, 3),
                "status": status,
                "trace_id": trace_id,
            }
            logger.info("kite_call", extra=extra)
            execution_audit.record_call(
                trace_id=trace_id, method=method_name, status=status,
                latency_ms=latency_ms, args=args, kwargs=kwargs, error=error_msg,
            )
            self._raise_on_kite_error(exc, method_name)
            raise

        latency_ms = (time.monotonic() - start) * 1000.0
        extra = {
            "service": "KiteClient",
            "method": method_name,
            "latency_ms": round(latency_ms, 3),
            "status": status,
            "trace_id": trace_id,
            "result_summary": _summarize(result),
        }
        logger.info("kite_call", extra=extra)
        execution_audit.record_call(
            trace_id=trace_id, method=method_name, status=status,
            latency_ms=latency_ms, args=args, kwargs=kwargs,
            extra={"result_summary": _summarize(result)},
        )
        return result

    def _call(self, method_name: str, *args: Any, **kwargs: Any) -> Any:
        """Invoke a KiteConnect method with rate limiter, circuit breaker, and retry."""
        # 1. Rate limiting
        try:
            self.rate_limiter.check(method_name)
        except RateLimitExceeded as exc:
            raise map_exception(exc, method=method_name) from exc

        # 2. Circuit breaker check
        if not self.circuit_breaker.allow():
            raise BrokerError(
                f"Circuit breaker is OPEN for method '{method_name}'. "
                "Requests are blocked until recovery timeout elapses."
            )

        # 3. Execute with retry
        try:
            result = self.retry_policy.execute(
                method_name, self._call_raw, method_name, *args, **kwargs
            )
        except MaxRetriesExceededError as exc:
            self.circuit_breaker.record_failure()
            raise map_exception(exc, method=method_name) from exc
        except Exception as exc:
            self.circuit_breaker.record_failure()
            raise

        # 4. Record success
        self.circuit_breaker.record_success()
        return result

    # ------------------------------------------------------------------
    # Order management
    # ------------------------------------------------------------------

    def place_order(self, variety, exchange, tradingsymbol, transaction_type, quantity,
                    product, order_type, price=None, validity=None, validity_ttl=None,
                    disclosed_quantity=None, trigger_price=None, iceberg_legs=None,
                    iceberg_quantity=None, auction_number=None, tag=None,
                    market_protection=None) -> dict[str, Any]:
        """Place a new order with deduplication check."""
        payload = {"symbol": tradingsymbol, "transaction_type": transaction_type, "quantity": quantity}
        if self.deduplicator.is_duplicate(payload):
            from backend_v2.core.logger import get_logger as get_core_logger
            get_core_logger(__name__).warning(
                "Blocked duplicate order submission for %s %s x%d",
                transaction_type, tradingsymbol, quantity,
            )
            return {"order_id": None, "status": "DUPLICATE_BLOCKED"}

        raw = self._call("place_order", variety, exchange, tradingsymbol,
                         transaction_type, quantity, product, order_type,
                         price=price, validity=validity, validity_ttl=validity_ttl,
                         disclosed_quantity=disclosed_quantity, trigger_price=trigger_price,
                         iceberg_legs=iceberg_legs, iceberg_quantity=iceberg_quantity,
                         auction_number=auction_number, tag=tag,
                         market_protection=market_protection)
        if isinstance(raw, str):
            return {"order_id": raw}
        return {"order_id": raw.get("order_id", ""), **_normalize(raw)}

    def modify_order(self, variety, order_id, parent_order_id=None, quantity=None,
                     price=None, order_type=None, trigger_price=None, validity=None,
                     disclosed_quantity=None, market_protection=None) -> dict[str, Any]:
        """Modify an existing order."""
        raw = self._call("modify_order", variety, order_id,
                         parent_order_id=parent_order_id, quantity=quantity,
                         price=price, order_type=order_type,
                         trigger_price=trigger_price, validity=validity,
                         disclosed_quantity=disclosed_quantity,
                         market_protection=market_protection)
        if isinstance(raw, str):
            return {"order_id": raw}
        return {"order_id": raw.get("order_id", ""), **_normalize(raw)}

    def cancel_order(self, variety, order_id, parent_order_id=None) -> dict[str, Any]:
        """Cancel an order."""
        raw = self._call("cancel_order", variety, order_id, parent_order_id=parent_order_id)
        if isinstance(raw, str):
            return {"order_id": raw}
        return {"order_id": raw.get("order_id", ""), **_normalize(raw)}

    def exit_order(self, variety, order_id, parent_order_id=None) -> dict[str, Any]:
        """Exit a CO (cover) order."""
        raw = self._call("exit_order", variety, order_id, parent_order_id=parent_order_id)
        if isinstance(raw, str):
            return {"order_id": raw}
        return {"order_id": raw.get("order_id", ""), **_normalize(raw)}

    # ------------------------------------------------------------------
    # Order / trade retrieval
    # ------------------------------------------------------------------

    def orders(self) -> list[dict[str, Any]]:
        raw = self._call("orders")
        return [_normalize(o) for o in raw] if isinstance(raw, list) else []

    def order_history(self, order_id: str) -> list[dict[str, Any]]:
        raw = self._call("order_history", order_id)
        return [_normalize(o) for o in raw] if isinstance(raw, list) else []

    def trades(self) -> list[dict[str, Any]]:
        raw = self._call("trades")
        return [_normalize(t) for t in raw] if isinstance(raw, list) else []

    def order_trades(self, order_id: str) -> list[dict[str, Any]]:
        raw = self._call("order_trades", order_id)
        return [_normalize(t) for t in raw] if isinstance(raw, list) else []

    # ------------------------------------------------------------------
    # Portfolio
    # ------------------------------------------------------------------

    def positions(self) -> list[dict[str, Any]]:
        raw = self._call("positions")
        if isinstance(raw, dict):
            net = raw.get("net", [])
            return [_normalize(p) for p in net] if isinstance(net, list) else []
        return []

    def holdings(self) -> list[dict[str, Any]]:
        raw = self._call("holdings")
        return [_normalize(h) for h in raw] if isinstance(raw, list) else []

    def margins(self, segment: str | None = None) -> dict[str, Any]:
        raw = self._call("margins", segment=segment)
        return _normalize(raw) if isinstance(raw, dict) else {}

    def profile(self) -> dict[str, Any]:
        raw = self._call("profile")
        return _normalize(raw) if isinstance(raw, dict) else {}

    def get_profile(self) -> dict[str, Any]:
        """
        Backward-compatible alias.

Older components (WebsocketManager._validate_session)
        still call get_profile().

        Delegate to profile() so both APIs remain supported.
        """
        return self.profile()

    # ------------------------------------------------------------------
    # Position conversion
    # ------------------------------------------------------------------

    def convert_position(self, exchange, tradingsymbol, transaction_type,
                         position_type, quantity, old_product, new_product) -> dict[str, Any]:
        raw = self._call("convert_position", exchange, tradingsymbol,
                         transaction_type, position_type, quantity,
                         old_product, new_product)
        if isinstance(raw, dict):
            return _normalize(raw)
        if isinstance(raw, str):
            return {"status": raw}
        return {}

    # ------------------------------------------------------------------
    # Instrument master
    # ------------------------------------------------------------------

    def instruments(self) -> list[dict[str, Any]]:
        """Fetch the full instrument master from Zerodha.

        Returns a list of instrument dicts (each with instrument_token,
        tradingsymbol, name, expiry, strike, lot_size, instrument_type,
        segment, exchange, etc.). Used to refresh the local instrument
        catalog owned by ``backend_v2.data.instrument_service``.
        """
        raw = self._call("instruments")
        if isinstance(raw, list):
            return [_normalize(i) for i in raw]
        if isinstance(raw, dict):
            return [_normalize(i) for i in raw.get("data", [])] if isinstance(raw.get("data"), list) else []
        return []


# ------------------------------------------------------------------
# Normalization helpers
# ------------------------------------------------------------------


def _normalize(obj: Any) -> dict[str, Any]:
    if obj is None:
        return {}
    if isinstance(obj, dict):
        return {k: _safe_value(v) for k, v in obj.items()}
    if hasattr(obj, "__dict__"):
        return {k: _safe_value(v) for k, v in obj.__dict__.items() if not k.startswith("_")}
    return {"value": obj}


def _safe_value(v: Any) -> Any:
    if isinstance(v, (str, int, float, bool, type(None))):
        return v
    if isinstance(v, (list, tuple)):
        return [_safe_value(i) for i in v]
    if isinstance(v, dict):
        return {k: _safe_value(val) for k, val in v.items()}
    return str(v)


def _summarize(result: Any, max_len: int = 200) -> str:
    text = str(result)
    return text[:max_len] + "..." if len(text) > max_len else text
