from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional


@dataclass(frozen=True)
class PortfolioSnapshot:
    broker: str
    holdings: List[Dict[str, Any]]


@dataclass(frozen=True)
class PositionSnapshot:
    broker: str
    instrument: Optional[str]
    quantity: Optional[float]
    average_price: Optional[float]
    ltp: Optional[float]
    pnl: Optional[float]


@dataclass(frozen=True)
class OrderSnapshot:
    broker: str
    order_id: Optional[str]
    instrument: Optional[str]
    quantity: Optional[float]
    filled_quantity: Optional[float]
    status: Optional[str]


@dataclass(frozen=True)
class TradeSnapshot:
    broker: str
    trade_id: Optional[str]
    order_id: Optional[str]
    instrument: Optional[str]
    quantity: Optional[float]
    trade_price: Optional[float]


@dataclass(frozen=True)
class MarginSnapshot:
    broker: str
    available: Optional[float]
    used: Optional[float]
    total: Optional[float]


def _payload_data(response: Any) -> Dict[str, Any]:
    if not isinstance(response, dict):
        return {}

    data = response.get("data")

    if isinstance(data, dict):
        return data

    return {}


def _records(response: Any) -> List[Dict[str, Any]]:
    if not isinstance(response, dict):
        return []

    data = response.get("data")

    if isinstance(data, list):
        return [
            item
            for item in data
            if isinstance(item, dict)
        ]

    if not isinstance(data, dict):
        return []

    for key in (
        "holdings",
        "positions",
        "orders",
        "trades",
        "tradeBook",
        "orderBook",
        "items",
        "records",
    ):
        value = data.get(key)

        if isinstance(value, list):
            return [
                item
                for item in value
                if isinstance(item, dict)
            ]

    return []


def _safe_float(value: Any) -> Optional[float]:
    if value is None:
        return None

    if isinstance(value, bool):
        return None

    if isinstance(value, (int, float)):
        return float(value)

    if isinstance(value, str):
        value = value.strip()

        if not value:
            return None

        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    return None


def _first(
    record: Dict[str, Any],
    *keys: str,
) -> Any:

    for key in keys:
        if key in record:
            return record[key]

    return None


class IndStocksReadOnlyNormalizer:
    """
    Broker-neutral read-only normalization boundary.

    No network operations.
    No authentication.
    No order operations.
    No smart-order operations.
    """

    BROKER = "INDSTOCKS"

    @classmethod
    def normalize_holdings(
        cls,
        response: Any,
    ) -> PortfolioSnapshot:

        records = _records(response)

        normalized = []

        for record in records:
            normalized.append(
                {
                    "instrument": _first(
                        record,
                        "instrument",
                        "symbol",
                        "tradingSymbol",
                        "tradingsymbol",
                        "securityId",
                        "isin",
                    ),
                    "quantity": _safe_float(
                        _first(
                            record,
                            "quantity",
                            "qty",
                            "holdingQty",
                        )
                    ),
                    "average_price": _safe_float(
                        _first(
                            record,
                            "averagePrice",
                            "avgPrice",
                            "average_price",
                        )
                    ),
                    "ltp": _safe_float(
                        _first(
                            record,
                            "ltp",
                            "lastPrice",
                            "last_price",
                        )
                    ),
                }
            )

        return PortfolioSnapshot(
            broker=cls.BROKER,
            holdings=normalized,
        )

    @classmethod
    def normalize_positions(
        cls,
        response: Any,
    ) -> List[PositionSnapshot]:

        result = []

        for record in _records(response):
            result.append(
                PositionSnapshot(
                    broker=cls.BROKER,
                    instrument=_first(
                        record,
                        "instrument",
                        "symbol",
                        "tradingSymbol",
                        "tradingsymbol",
                        "securityId",
                    ),
                    quantity=_safe_float(
                        _first(
                            record,
                            "quantity",
                            "qty",
                            "netQty",
                        )
                    ),
                    average_price=_safe_float(
                        _first(
                            record,
                            "averagePrice",
                            "avgPrice",
                            "average_price",
                            "buyAvg",
                        )
                    ),
                    ltp=_safe_float(
                        _first(
                            record,
                            "ltp",
                            "lastPrice",
                            "last_price",
                        )
                    ),
                    pnl=_safe_float(
                        _first(
                            record,
                            "pnl",
                            "P&L",
                            "profitLoss",
                            "profit_loss",
                        )
                    ),
                )
            )

        return result

    @classmethod
    def normalize_orders(
        cls,
        response: Any,
    ) -> List[OrderSnapshot]:

        result = []

        for record in _records(response):
            result.append(
                OrderSnapshot(
                    broker=cls.BROKER,
                    order_id=_first(
                        record,
                        "orderId",
                        "order_id",
                        "id",
                    ),
                    instrument=_first(
                        record,
                        "instrument",
                        "symbol",
                        "tradingSymbol",
                        "tradingsymbol",
                        "securityId",
                    ),
                    quantity=_safe_float(
                        _first(
                            record,
                            "quantity",
                            "qty",
                            "orderQty",
                        )
                    ),
                    filled_quantity=_safe_float(
                        _first(
                            record,
                            "filledQuantity",
                            "filledQty",
                            "filled_quantity",
                        )
                    ),
                    status=_first(
                        record,
                        "status",
                        "orderStatus",
                    ),
                )
            )

        return result

    @classmethod
    def normalize_trades(
        cls,
        response: Any,
    ) -> List[TradeSnapshot]:

        result = []

        for record in _records(response):
            result.append(
                TradeSnapshot(
                    broker=cls.BROKER,
                    trade_id=_first(
                        record,
                        "tradeId",
                        "trade_id",
                        "id",
                    ),
                    order_id=_first(
                        record,
                        "orderId",
                        "order_id",
                    ),
                    instrument=_first(
                        record,
                        "instrument",
                        "symbol",
                        "tradingSymbol",
                        "tradingsymbol",
                        "securityId",
                    ),
                    quantity=_safe_float(
                        _first(
                            record,
                            "quantity",
                            "qty",
                            "tradeQty",
                        )
                    ),
                    trade_price=_safe_float(
                        _first(
                            record,
                            "tradePrice",
                            "price",
                            "averagePrice",
                        )
                    ),
                )
            )

        return result

    @classmethod
    def normalize_margin(
        cls,
        response: Any,
    ) -> MarginSnapshot:

        data = _payload_data(response)

        if not data and isinstance(response, dict):
            data = response

        return MarginSnapshot(
            broker=cls.BROKER,
            available=_safe_float(
                _first(
                    data,
                    "available",
                    "availableMargin",
                    "available_margin",
                    "cashAvailable",
                )
            ),
            used=_safe_float(
                _first(
                    data,
                    "used",
                    "usedMargin",
                    "used_margin",
                )
            ),
            total=_safe_float(
                _first(
                    data,
                    "total",
                    "totalMargin",
                    "total_margin",
                )
            ),
        )

    @staticmethod
    def to_dict(value: Any) -> Any:

        if hasattr(value, "__dataclass_fields__"):
            return asdict(value)

        if isinstance(value, list):
            return [
                IndStocksReadOnlyNormalizer.to_dict(item)
                for item in value
            ]

        if isinstance(value, dict):
            return {
                key: IndStocksReadOnlyNormalizer.to_dict(val)
                for key, val in value.items()
            }

        return value

    @classmethod
    def normalize_bundle(
        cls,
        holdings: Any,
        positions: Any,
        orders: Any,
        trades: Any,
        margin: Any,
    ) -> Dict[str, Any]:

        return {
            "portfolio": cls.to_dict(
                cls.normalize_holdings(holdings)
            ),
            "positions": cls.to_dict(
                cls.normalize_positions(positions)
            ),
            "orders": cls.to_dict(
                cls.normalize_orders(orders)
            ),
            "trades": cls.to_dict(
                cls.normalize_trades(trades)
            ),
            "margin": cls.to_dict(
                cls.normalize_margin(margin)
            ),
        }
