
"""
M2 Broker Adapter Contract.

This module defines the broker-neutral interface used by the
execution layer.

Design rules:
- No broker fallback.
- No broker-specific implementation here.
- Zerodha and IndStocks remain independent.
- Order methods are part of the contract, but a broker may
  explicitly reject unsupported operations.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class BrokerAdapter(ABC):
    """
    Broker-neutral contract.

    The contract deliberately uses the semantic operations already
    present in the existing application instead of exposing a
    broker-specific SDK type.
    """

    name: str = "unknown"

    @abstractmethod
    def get_profile(self) -> Any:
        """Return broker account/profile information."""
        raise NotImplementedError

    @abstractmethod
    def get_margins(self) -> Any:
        """Return broker margin information."""
        raise NotImplementedError

    @abstractmethod
    def get_positions(self) -> Any:
        """Return broker positions."""
        raise NotImplementedError

    @abstractmethod
    def get_holdings(self) -> Any:
        """Return broker holdings."""
        raise NotImplementedError

    @abstractmethod
    def get_orders(self) -> Any:
        """Return broker orders."""
        raise NotImplementedError

    @abstractmethod
    def get_order_history(self, order_id: str) -> Any:
        """Return order history."""
        raise NotImplementedError

    @abstractmethod
    def get_trades(self) -> Any:
        """Return broker trades."""
        raise NotImplementedError

    @abstractmethod
    def place_order(self, **kwargs: Any) -> Any:
        """Place an order."""
        raise NotImplementedError

    @abstractmethod
    def modify_order(self, **kwargs: Any) -> Any:
        """Modify an order."""
        raise NotImplementedError

    @abstractmethod
    def cancel_order(self, **kwargs: Any) -> Any:
        """Cancel an order."""
        raise NotImplementedError

    def orders(self) -> Any:
        """
        Compatibility alias used by existing Layer 9 code.
        """
        return self.get_orders()

    def positions(self) -> Any:
        """Compatibility alias."""
        return self.get_positions()

    def holdings(self) -> Any:
        """Compatibility alias."""
        return self.get_holdings()

    def margins(self) -> Any:
        """Compatibility alias."""
        return self.get_margins()

    def profile(self) -> Any:
        """Compatibility alias."""
        return self.get_profile()

    def order_history(self, order_id: str) -> Any:
        """Compatibility alias."""
        return self.get_order_history(order_id)

    def trades(self) -> Any:
        """Compatibility alias."""
        return self.get_trades()

    def broker_name(self) -> str:
        return self.name
