"""Production-grade Zerodha order payload builder.

Translates trading signals into validated Zerodha-compatible order dicts.
Does NOT place orders — only builds and validates the payload.
"""

from __future__ import annotations

import logging
from dataclasses import asdict, is_dataclass
from enum import Enum
from typing import Any

from backend_v2.core.contracts import Execution, Signal

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Supported enums for validation
# ---------------------------------------------------------------------------


class TransactionType(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class OrderType(str, Enum):
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    SL = "SL"
    SL_M = "SL-M"


class ProductType(str, Enum):
    MIS = "MIS"
    NRML = "NRML"
    CNC = "CNC"
    CO = "CO"


class Variety(str, Enum):
    REGULAR = "regular"
    CO = "co"
    AMO = "amo"
    ICEBERG = "iceberg"
    AUCTION = "auction"


class Validity(str, Enum):
    DAY = "DAY"
    IOC = "IOC"
    TTL = "TTL"


# ---------------------------------------------------------------------------
# Order payload field sets
# ---------------------------------------------------------------------------

ORDER_PAYLOAD_FIELDS = frozenset({
    "tradingsymbol",
    "exchange",
    "transaction_type",
    "order_type",
    "quantity",
    "product",
    "variety",
    "validity",
    "trigger_price",
    "price",
    "disclosed_quantity",
    "tag",
})

REQUIRED_FIELDS = frozenset({
    "tradingsymbol",
    "exchange",
    "transaction_type",
    "order_type",
    "quantity",
    "product",
    "variety",
})


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------


class OrderValidationError(ValueError):
    """Raised when an order payload field is invalid."""


def _validate_order_payload(payload: dict[str, Any]) -> None:
    """Validate every field in the order payload.

    Raises ``OrderValidationError`` on any violation.
    """
    _validate_required_fields(payload)
    _validate_enums(payload)
    _validate_numeric_fields(payload)
    _validate_string_fields(payload)


def _validate_required_fields(payload: dict[str, Any]) -> None:
    missing = REQUIRED_FIELDS - set(payload.keys())
    if missing:
        raise OrderValidationError(f"Missing required order fields: {sorted(missing)}")
    for field in REQUIRED_FIELDS:
        value = payload.get(field)
        if value is None or (isinstance(value, (str, list)) and len(value) == 0):
            raise OrderValidationError(
                f"Required field '{field}' is empty or None"
            )


def _validate_enums(payload: dict[str, Any]) -> None:
    transaction_type = payload.get("transaction_type")
    if transaction_type and transaction_type not in TransactionType._value2member_map_:
        raise OrderValidationError(
            f"Invalid transaction_type '{transaction_type}'. "
            f"Must be one of {[e.value for e in TransactionType]}"
        )

    order_type = payload.get("order_type")
    if order_type and order_type not in OrderType._value2member_map_:
        raise OrderValidationError(
            f"Invalid order_type '{order_type}'. "
            f"Must be one of {[e.value for e in OrderType]}"
        )

    product = payload.get("product")
    if product and product not in ProductType._value2member_map_:
        raise OrderValidationError(
            f"Invalid product '{product}'. "
            f"Must be one of {[e.value for e in ProductType]}"
        )

    variety = payload.get("variety")
    if variety and variety not in Variety._value2member_map_:
        raise OrderValidationError(
            f"Invalid variety '{variety}'. "
            f"Must be one of {[e.value for e in Variety]}"
        )

    validity = payload.get("validity")
    if validity and validity not in Validity._value2member_map_:
        raise OrderValidationError(
            f"Invalid validity '{validity}'. "
            f"Must be one of {[e.value for e in Validity]}"
        )


def _validate_numeric_fields(payload: dict[str, Any]) -> None:
    quantity = payload.get("quantity")
    if quantity is not None:
        if not isinstance(quantity, int) or quantity <= 0:
            raise OrderValidationError(
                f"quantity must be a positive integer, got {quantity!r}"
            )

    price = payload.get("price")
    if price is not None:
        if not isinstance(price, (int, float)) or price < 0:
            raise OrderValidationError(
                f"price must be a non-negative number, got {price!r}"
            )
        order_type = payload.get("order_type")
        if order_type in (OrderType.LIMIT.value, OrderType.SL.value, OrderType.SL_M.value):
            if price <= 0:
                raise OrderValidationError(
                    f"price must be > 0 for {order_type} orders, got {price!r}"
                )

    trigger_price = payload.get("trigger_price")
    if trigger_price is not None:
        if not isinstance(trigger_price, (int, float)) or trigger_price <= 0:
            raise OrderValidationError(
                f"trigger_price must be a positive number, got {trigger_price!r}"
            )
        order_type = payload.get("order_type")
        if order_type in (OrderType.SL.value, OrderType.SL_M.value):
            if trigger_price <= 0:
                raise OrderValidationError(
                    f"trigger_price must be > 0 for {order_type} orders, "
                    f"got {trigger_price!r}"
                )

    disclosed_quantity = payload.get("disclosed_quantity")
    if disclosed_quantity is not None:
        if not isinstance(disclosed_quantity, int) or disclosed_quantity < 0:
            raise OrderValidationError(
                f"disclosed_quantity must be a non-negative integer, "
                f"got {disclosed_quantity!r}"
            )
        if quantity is not None and disclosed_quantity > quantity:
            raise OrderValidationError(
                f"disclosed_quantity ({disclosed_quantity}) cannot exceed "
                f"quantity ({quantity})"
            )


def _validate_string_fields(payload: dict[str, Any]) -> None:
    tradingsymbol = payload.get("tradingsymbol")
    if tradingsymbol is not None:
        if not isinstance(tradingsymbol, str) or len(tradingsymbol.strip()) == 0:
            raise OrderValidationError(
                f"tradingsymbol must be a non-empty string, got {tradingsymbol!r}"
            )

    exchange = payload.get("exchange")
    if exchange is not None:
        if not isinstance(exchange, str) or len(exchange.strip()) == 0:
            raise OrderValidationError(
                f"exchange must be a non-empty string, got {exchange!r}"
            )

    tag = payload.get("tag")
    if tag is not None:
        if not isinstance(tag, str) or len(tag.strip()) == 0:
            tag = None  # silently coerce empty tag to None


# ---------------------------------------------------------------------------
# Action / order-type mapping
# ---------------------------------------------------------------------------

_ACTION_TO_TRANSACTION_TYPE: dict[str, str] = {
    "BUY": TransactionType.BUY.value,
    "SELL": TransactionType.SELL.value,
    "EXIT": TransactionType.SELL.value,
}

_ACTION_TO_ORDER_TYPE: dict[str, str] = {
    "BUY": OrderType.MARKET.value,
    "SELL": OrderType.MARKET.value,
    "EXIT": OrderType.MARKET.value,
}

_VALID_ACTIONS = frozenset({"BUY", "SELL", "EXIT"})


# ---------------------------------------------------------------------------
# OrderBuilder
# ---------------------------------------------------------------------------


class OrderBuilder:
    """Build and validate a complete Zerodha order payload.

    Usage::

        builder = OrderBuilder()
        payload = builder.build(
            signal=my_signal,
            exchange="NFO",
            product="MIS",
        )
        # payload is a validated dict ready for KiteClient.place_order(**payload)
    """

    def __init__(self) -> None:
        self.default_quantity = 1
        self.default_product = ProductType.MIS.value
        self.default_variety = Variety.REGULAR.value
        self.default_validity = Validity.DAY.value

    def build(
        self,
        signal: Signal | dict[str, Any] | None = None,
        *,
        tradingsymbol: str | None = None,
        exchange: str | None = None,
        transaction_type: str | None = None,
        order_type: str | None = None,
        quantity: int | None = None,
        product: str | None = None,
        variety: str | None = None,
        validity: str | None = None,
        trigger_price: float | None = None,
        price: float | None = None,
        disclosed_quantity: int | None = None,
        tag: str | None = None,
    ) -> dict[str, Any]:
        """Build and validate a complete Zerodha order payload.

        Accepts a ``Signal`` (or dict) for legacy compatibility, plus
        explicit keyword overrides.  Explicit parameters take precedence.

        Returns a validated ``dict`` ready for ``KiteClient.place_order(**payload)``.
        """
        # --- Resolve action / transaction_type from signal ---
        action: str | None = None
        if signal is not None:
            action = self._resolve_action(signal)
            if transaction_type is None and action is not None:
                transaction_type = _ACTION_TO_TRANSACTION_TYPE.get(action)
            if order_type is None and action is not None:
                order_type = _ACTION_TO_ORDER_TYPE.get(action)

        # --- Build raw payload ---
        payload: dict[str, Any] = {
            "tradingsymbol": tradingsymbol or self._resolve_symbol(signal),
            "exchange": exchange or "NFO",
            "transaction_type": transaction_type or TransactionType.BUY.value,
            "order_type": order_type or OrderType.MARKET.value,
            "quantity": quantity or self._resolve_quantity(signal) or self.default_quantity,
            "product": product or self.default_product,
            "variety": variety or self.default_variety,
            "validity": validity or self.default_validity,
        }

        # --- Optional fields (only set if explicitly provided) ---
        if trigger_price is not None:
            payload["trigger_price"] = trigger_price
        if price is not None:
            payload["price"] = price
        if disclosed_quantity is not None:
            payload["disclosed_quantity"] = disclosed_quantity
        if tag is not None:
            payload["tag"] = tag

        # --- Strip unknown fields ---
        payload = {k: v for k, v in payload.items() if k in ORDER_PAYLOAD_FIELDS}

        # --- Validate ---
        _validate_order_payload(payload)

        logger.info(
            "Order payload built: %s %s %s x%s on %s",
            payload["transaction_type"],
            payload["tradingsymbol"],
            payload["order_type"],
            payload["quantity"],
            payload["exchange"],
        )
        return payload

    # ------------------------------------------------------------------
    # Internal resolvers
    # ------------------------------------------------------------------

    @staticmethod
    def _resolve_action(signal: Signal | dict[str, Any]) -> str | None:
        if isinstance(signal, Signal):
            return signal.action.upper() if signal.action else None
        if isinstance(signal, dict):
            action = signal.get("action")
            return action.upper() if action else None
        return None

    @staticmethod
    def _resolve_symbol(signal: Signal | dict[str, Any] | None) -> str:
        if signal is None:
            return "UNKNOWN"
        if isinstance(signal, Signal):
            return signal.symbol or "UNKNOWN"
        if isinstance(signal, dict):
            instrument = signal.get("instrument")
            if isinstance(instrument, dict):
                tradingsymbol = instrument.get("tradingsymbol") or instrument.get("trading_symbol")
                if tradingsymbol:
                    return str(tradingsymbol)
            metadata = signal.get("metadata")
            if isinstance(metadata, dict):
                tradingsymbol = metadata.get("tradingsymbol") or metadata.get("trading_symbol")
                if tradingsymbol:
                    return str(tradingsymbol)
            return str(signal.get("symbol", "UNKNOWN"))
        return "UNKNOWN"

    @staticmethod
    def _resolve_quantity(signal: Signal | dict[str, Any] | None) -> int | None:
        if signal is None:
            return None
        if isinstance(signal, Signal):
            return getattr(signal, "quantity", None)
        if isinstance(signal, dict):
            return signal.get("quantity")
        return None

    # ------------------------------------------------------------------
    # Execution contract builder
    # ------------------------------------------------------------------

    def to_execution(
        self,
        payload: dict[str, Any],
        order_id: str | None = None,
        broker: str = "zerodha",
        status: str = "PENDING",
    ) -> Execution:
        """Convert a validated order payload into an ``Execution`` contract."""
        return Execution(
            symbol=payload.get("tradingsymbol", "UNKNOWN"),
            action=payload.get("transaction_type", "HOLD"),
            quantity=payload.get("quantity", 0),
            order_id=order_id,
            broker=broker,
            status=status,
            metadata={"order_payload": payload},
        )

