"""BrokerStatusService — single source of truth for broker connection status.

Both the dashboard header and the broker status endpoint consume this
service, eliminating duplication of broker status logic.

Consumers:
  - DashboardHeaderService.get_dashboard_header()  → broker_status
  - broker_status_router.broker_connection_status() → broker.connected / broker.status
"""

from __future__ import annotations
from backend_v2.broker.indstocks_resolver import get_indstocks_broker

import logging
from typing import Any

from backend_v2.core.dependencies import get_broker_auth_service

logger = logging.getLogger(__name__)


class BrokerStatusService:
    """Provide broker connection status via BrokerAuthService.

    This is intentionally lightweight — it only handles the connection
    status flag. Detailed broker diagnostics (margins, positions, orders,
    circuit breaker, rate limiter) remain in the dedicated broker_status_router.
    """

    def is_connected(self) -> bool:
        """Return True if the broker is connected and authenticated."""
        try:
            service = get_broker_auth_service()
            if service is None:
                return False
            status_payload = service.get_status()
            if isinstance(status_payload, dict):
                return bool(
                    status_payload.get("connected")
                    or status_payload.get("logged_in", False)
                )
            return False
        except Exception:
            logger.debug("BrokerStatusService.is_connected() failed", exc_info=True)
            return False

    def get_status(self) -> str:
        """Return a human-readable status string.

        Returns:
            "CONNECTED"      — broker is authenticated and reachable
            "AUTH_REQUIRED"  — broker not yet authenticated
            "DISCONNECTED"   — broker is disconnected or errored
        """
        try:
            service = get_broker_auth_service()
            if service is None:
                return "AUTH_REQUIRED"
            status_payload = service.get_status()
            if isinstance(status_payload, dict):
                if status_payload.get("connected") or status_payload.get("logged_in", False):
                    return "CONNECTED"
                return status_payload.get("status", "AUTH_REQUIRED")
            return "AUTH_REQUIRED"
        except Exception:
            logger.debug("BrokerStatusService.get_status() failed", exc_info=True)
            return "DISCONNECTED"


# Global singleton
broker_status_service = BrokerStatusService()