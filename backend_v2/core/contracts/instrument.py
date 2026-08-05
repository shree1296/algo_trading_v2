"""Canonical multi-asset instrument contract for backend_v2."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class Instrument:
    """Broker-neutral instrument identity."""

    id: str
    symbol: str
    tradingsymbol: str | None = None
    exchange: str | None = None
    segment: str | None = None
    instrument_type: str | None = None
    asset_class: str | None = None
    instrument_token: str | int | None = None
    security_id: str | int | None = None
    exchange_token: str | int | None = None
    expiry: str | None = None
    strike: str | int | float | None = None
    option_type: str | None = None
    lot_size: int | None = None
    tick_size: float | None = None
    broker: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_payload(
        cls,
        payload: dict[str, Any] | None,
        *,
        fallback_symbol: str = "UNKNOWN",
    ) -> "Instrument":
        payload = payload or {}
        metadata = payload.get("metadata") if isinstance(payload.get("metadata"), dict) else {}
        existing = payload.get("instrument") if isinstance(payload.get("instrument"), dict) else {}
        symbol = str(existing.get("symbol") or payload.get("symbol") or metadata.get("symbol") or fallback_symbol)
        instrument_token = existing.get("instrument_token") or metadata.get("instrument_token") or metadata.get("token")
        security_id = existing.get("security_id") or metadata.get("security_id")
        tradingsymbol = (
            existing.get("tradingsymbol")
            or existing.get("trading_symbol")
            or metadata.get("tradingsymbol")
            or metadata.get("trading_symbol")
            or symbol
        )
        identifier = existing.get("id") or instrument_token or security_id or tradingsymbol or symbol
        return cls(
            id=str(identifier),
            symbol=symbol,
            tradingsymbol=str(tradingsymbol) if tradingsymbol is not None else None,
            exchange=existing.get("exchange") or metadata.get("exchange") or payload.get("exchange"),
            segment=existing.get("segment") or metadata.get("segment"),
            instrument_type=existing.get("instrument_type") or metadata.get("instrument_type"),
            asset_class=existing.get("asset_class") or metadata.get("asset_class"),
            instrument_token=instrument_token,
            security_id=security_id,
            exchange_token=existing.get("exchange_token") or metadata.get("exchange_token"),
            expiry=existing.get("expiry") or metadata.get("expiry") or payload.get("expiry"),
            strike=existing.get("strike") or metadata.get("strike") or payload.get("strike"),
            option_type=existing.get("option_type") or metadata.get("option_type") or payload.get("option_type"),
            lot_size=existing.get("lot_size") or metadata.get("lot_size"),
            tick_size=existing.get("tick_size") or metadata.get("tick_size"),
            broker=existing.get("broker") or metadata.get("broker"),
            metadata=dict(existing.get("metadata") or {}),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "symbol": self.symbol,
            "tradingsymbol": self.tradingsymbol,
            "exchange": self.exchange,
            "segment": self.segment,
            "instrument_type": self.instrument_type,
            "asset_class": self.asset_class,
            "instrument_token": self.instrument_token,
            "security_id": self.security_id,
            "exchange_token": self.exchange_token,
            "expiry": self.expiry,
            "strike": self.strike,
            "option_type": self.option_type,
            "lot_size": self.lot_size,
            "tick_size": self.tick_size,
            "broker": self.broker,
            "metadata": self.metadata,
        }
