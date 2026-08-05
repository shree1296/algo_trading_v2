"""Normalize Zerodha KiteConnect exceptions into internal exception types.

Higher layers (``broker_router``, ``execution_engine``) should never depend
directly on Kite exception classes.  This mapper translates every Kite
exception into one of the following:

  - ``AuthenticationExpired`` — token expired, needs re-auth
  - ``BrokerUnavailable`` — broker API is unreachable / timeout
  - ``OrderRejected`` — broker rejected the order
  - ``InvalidOrder`` — malformed order parameters
  - ``PermissionDenied`` — API key lacks permissions
  - ``BrokerInternalError`` — everything else (catch-all)
"""

from __future__ import annotations

from typing import Any


# ------------------------------------------------------------------
# Internal exception hierarchy
# ------------------------------------------------------------------


class BrokerError(Exception):
    """Base for all broker-mapped exceptions."""

    def __init__(self, message: str, original: Exception | None = None, **context: Any) -> None:
        self.original = original
        self.context = context  # Extra structured payload (order_id, symbol, etc.)
        super().__init__(message)


class AuthenticationExpired(BrokerError):
    """Access token expired or invalid — caller must re-authenticate."""


class BrokerUnavailable(BrokerError):
    """Broker API unreachable, timed out, or returned a network error."""


class OrderRejected(BrokerError):
    """Broker rejected the order (insufficient margin, bad price, etc.)."""


class InvalidOrder(BrokerError):
    """Order parameters are invalid (bad exchange, symbol format, etc.)."""


class PermissionDenied(BrokerError):
    """API key lacks the required permissions for this operation."""


class BrokerInternalError(BrokerError):
    """Catch-all for Kite exceptions that don't match the above."""


# ------------------------------------------------------------------
# Mapping registry
# ------------------------------------------------------------------

_MAPPING_RULES: list[tuple[set[str], type[BrokerError], str]] = [
    # Order-level errors
    ({"OrderException"}, OrderRejected, "Order rejected by broker"),
    # Input / validation errors
    ({"InputException"}, InvalidOrder, "Invalid order parameters"),
    # Auth errors
    ({"TokenException"}, AuthenticationExpired, "Access token expired"),
    # Permission errors
    ({"PermissionException"}, PermissionDenied, "Permission denied"),
    # Network / server errors
    ({"NetworkException", "DataException"}, BrokerUnavailable, "Broker unavailable or timeout"),
    # Catch-all
    ({"GeneralException"}, BrokerInternalError, "Broker internal error"),
]


def map_exception(exc: Exception, **context: Any) -> BrokerError:
    """Translate a KiteConnect exception into a ``BrokerError`` subclass.

    Args:
        exc: The original exception (typically from ``kiteconnect``).
        context: Optional structured context (``order_id``, ``symbol``, etc.).

    Returns:
        A ``BrokerError`` instance matching the exception type.
    """
    exc_name = type(exc).__name__

    for names, error_class, default_msg in _MAPPING_RULES:
        if exc_name in names:
            return error_class(f"{default_msg}: {exc}", original=exc, **context)

    # Fallback
    return BrokerInternalError(
        f"Unhandled broker exception ({exc_name}): {exc}",
        original=exc,
        **context,
    )

