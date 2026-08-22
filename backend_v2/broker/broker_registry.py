from __future__ import annotations

from typing import Dict, Optional

from backend_v2.broker.broker_interface import BrokerInterface


class BrokerRegistry:
    """
    Local broker registry.

    This registry performs no network operations.
    """

    def __init__(self) -> None:
        self._brokers: Dict[str, BrokerInterface] = {}

    def register(
        self,
        broker: BrokerInterface,
    ) -> None:

        broker_name = broker.broker_name.strip().lower()

        if not broker_name:
            raise ValueError(
                "Broker name cannot be empty"
            )

        self._brokers[broker_name] = broker

    def unregister(
        self,
        broker_name: str,
    ) -> Optional[BrokerInterface]:

        normalized_name = (
            broker_name.strip().lower()
        )

        return self._brokers.pop(
            normalized_name,
            None,
        )

    def get(
        self,
        broker_name: str,
    ) -> Optional[BrokerInterface]:

        normalized_name = (
            broker_name.strip().lower()
        )

        return self._brokers.get(
            normalized_name
        )

    def list_brokers(self) -> Dict[str, BrokerInterface]:

        return dict(
            self._brokers
        )

    def clear(self) -> None:

        self._brokers.clear()


broker_registry = BrokerRegistry()
