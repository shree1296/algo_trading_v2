from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, Iterable, List, Optional


class BrokerInterface(ABC):
    """
    Common broker boundary.

    Phase 1 intentionally defines contracts only.

    Implementations must not assume that:
        - network access is available
        - authentication has completed
        - WebSocket connectivity exists
        - subscriptions are active
        - order execution is permitted
    """

    @property
    @abstractmethod
    def broker_name(self) -> str:
        """
        Stable broker identifier.
        """
        raise NotImplementedError

    @abstractmethod
    def connect(self) -> bool:
        """
        Broker lifecycle connect boundary.
        """
        raise NotImplementedError

    @abstractmethod
    def disconnect(self) -> bool:
        """
        Broker lifecycle disconnect boundary.
        """
        raise NotImplementedError

    @abstractmethod
    def start(self) -> bool:
        """
        Start broker lifecycle.
        """
        raise NotImplementedError

    @abstractmethod
    def stop(self) -> bool:
        """
        Stop broker lifecycle.
        """
        raise NotImplementedError

    @abstractmethod
    def subscribe(
        self,
        instruments: Iterable[Any],
    ) -> bool:
        """
        Local subscription intent boundary.

        Phase 1 must not create external subscriptions.
        """
        raise NotImplementedError

    @abstractmethod
    def unsubscribe(
        self,
        instruments: Iterable[Any],
    ) -> bool:
        """
        Local subscription removal boundary.

        Phase 1 must not create external requests.
        """
        raise NotImplementedError

    @abstractmethod
    def get_health(self) -> Dict[str, Any]:
        """
        Return local broker health information.
        """
        raise NotImplementedError
