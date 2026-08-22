"""
Broker-neutral market-data adapter boundary.

M3-14.

This module intentionally does not contain:
- order methods
- Layer 9 logic
- EventBus ownership
- Zerodha implementation
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Callable, Dict, Iterable, Optional


class BrokerMarketDataAdapter(ABC):
    """
    Broker-neutral market-data interface.
    """

    @abstractmethod
    def connect(self):
        raise NotImplementedError

    @abstractmethod
    def close(self) -> None:
        raise NotImplementedError

    @abstractmethod
    def reconnect(self):
        raise NotImplementedError

    @abstractmethod
    def subscribe(
        self,
        instruments: Iterable[str],
        mode: str = "ltp",
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    def unsubscribe(
        self,
        instruments: Iterable[str],
        mode: str = "ltp",
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    def is_connected(self) -> bool:
        raise NotImplementedError

    @abstractmethod
    def health(self) -> Dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def on_tick(
        self,
        callback: Callable[[Dict[str, Any]], None],
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    def on_error(
        self,
        callback: Callable[[Exception], None],
    ) -> None:
        raise NotImplementedError


class IndStocksMarketDataAdapter(
    BrokerMarketDataAdapter
):
    """
    IndStocks-specific market-data adapter.

    This adapter owns broker-specific transport and parsing.
    It does not own EventBus or Layer-1 market state.
    """

    def __init__(
        self,
        transport=None,
        normalizer=None,
    ) -> None:

        if transport is None:

            from backend_v2.broker.indstocks.websocket import (
                INDstocksWebSocket,
            )

            transport = INDstocksWebSocket()

        self.transport = transport

        self.normalizer = normalizer

        self._tick_callbacks = []

        self._error_callbacks = []

        self.transport.on_tick(
            self._handle_transport_tick
        )

        self.transport.on_error(
            self._handle_transport_error
        )

    def connect(self):

        return self.transport.connect()

    def close(self) -> None:

        self.transport.close()

    def reconnect(self):

        return self.transport.reconnect()

    def subscribe(
        self,
        instruments: Iterable[str],
        mode: str = "ltp",
    ) -> None:

        self.transport.subscribe(
            instruments,
            mode=mode,
        )

    def unsubscribe(
        self,
        instruments: Iterable[str],
        mode: str = "ltp",
    ) -> None:

        self.transport.unsubscribe(
            instruments,
            mode=mode,
        )

    def is_connected(self) -> bool:

        return self.transport.is_connected()

    def health(self) -> Dict[str, Any]:

        return self.transport.health()

    def on_tick(
        self,
        callback: Callable[
            [Dict[str, Any]],
            None,
        ],
    ) -> None:

        if not callable(callback):

            raise TypeError(
                "tick callback must be callable."
            )

        self._tick_callbacks.append(
            callback
        )

    def on_error(
        self,
        callback: Callable[
            [Exception],
            None,
        ],
    ) -> None:

        if not callable(callback):

            raise TypeError(
                "error callback must be callable."
            )

        self._error_callbacks.append(
            callback
        )

    def _handle_transport_tick(
        self,
        broker_payload: Dict[str, Any],
    ) -> None:

        canonical = self._normalize(
            broker_payload
        )

        for callback in list(
            self._tick_callbacks
        ):

            callback(canonical)

    def _handle_transport_error(
        self,
        exc: Exception,
    ) -> None:

        for callback in list(
            self._error_callbacks
        ):

            callback(exc)

    def _normalize(
        self,
        broker_payload: Dict[str, Any],
    ) -> Dict[str, Any]:

        if self.normalizer is None:

            return self._basic_canonical_tick(
                broker_payload
            )

        return self.normalizer.normalize(
            broker_payload
        )

    @staticmethod
    def _basic_canonical_tick(
        broker_payload: Dict[str, Any],
    ) -> Dict[str, Any]:

        data = (
            broker_payload.get("data")
            or {}
        )

        ltp = (
            data.get(
                "ltp"
            )
            or data.get(
                "live_price"
            )
        )

        timestamp = (
            broker_payload.get(
                "timestamp"
            )
        )

        instrument = (
            broker_payload.get(
                "instrument"
            )
        )

        return {
            "ltp": ltp,
            "last_price": ltp,
            "timestamp": timestamp,
            "event_timestamp": timestamp,
            "received_timestamp": timestamp,
            "volume": data.get(
                "volume",
                0,
            ),
            "oi": data.get(
                "oi",
                0,
            ),
            "bid": data.get(
                "bid",
                0,
            ),
            "ask": data.get(
                "ask",
                0,
            ),
            "instrument": instrument,
            "broker": "indstocks",
            "raw": broker_payload,
        }
