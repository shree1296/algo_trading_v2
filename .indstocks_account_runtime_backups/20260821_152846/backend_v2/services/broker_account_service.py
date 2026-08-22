"""
Broker Account Service

Single source of truth for broker account information.

Responsibilities:
- Fetch broker account information
- Cache broker responses for a short duration
- Provide a consistent interface to consumers

Must NOT:
- Execute orders
- Perform business logic
- Allocate capital
- Generate dashboard responses
- Compute trading decisions
"""

from __future__ import annotations

import logging
import threading
import time
from copy import deepcopy
from typing import Any

from backend_v2.core import dependencies as deps

logger = logging.getLogger(__name__)


class BrokerAccountService:
    """
    Read-only broker account service.

    Provides cached access to:
        - Margins
        - Profile
        - Positions
        - Holdings

    All broker communication is centralized here.
    """

    CACHE_SECONDS = 3

    def __init__(self) -> None:
        self._cache: dict[str, Any] = {
            "profile": {},
            "margins": {},
            "positions": [],
            "holdings": [],
        }

        self._last_refresh: float = 0.0

        self._lock = threading.Lock()

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _broker(self):
        """
        Returns the broker authentication service.

        BrokerAccountService never talks directly to KiteConnect.
        It only communicates through ZerodhaAuth.
        """
        return deps.get_broker_auth_service()

    def _cache_valid(self) -> bool:
        return (
            time.time() - self._last_refresh
        ) < self.CACHE_SECONDS

    # ------------------------------------------------------------------
    # Refresh
    # ------------------------------------------------------------------

    def refresh(self, force: bool = False) -> None:
        """
        Refresh broker account data.

        Uses a TTL cache to avoid repeatedly calling
        broker APIs during dashboard refreshes.

        force=True bypasses the cache.
        """

        with self._lock:

            if not force and self._cache_valid():
                return

            broker = self._broker()

            try:
                profile = broker.get_profile() or {}
            except Exception:
                logger.exception("Failed to fetch broker profile")
                profile = {}

            try:
                margins = broker.get_margins() or {}
            except Exception:
                logger.exception("Failed to fetch broker margins")
                margins = {}

            try:
                positions = broker.get_positions() or []
            except Exception:
                logger.exception("Failed to fetch broker positions")
                positions = []

            try:
                holdings = broker.get_holdings() or []
            except Exception:
                logger.exception("Failed to fetch broker holdings")
                holdings = []

            self._cache = {
                "profile": profile,
                "margins": margins,
                "positions": positions,
                "holdings": holdings,
            }

            self._last_refresh = time.time()

            logger.debug(
                "Broker account cache refreshed successfully"
            )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def invalidate_cache(self) -> None:
        """
        Force next request to hit the broker.
        """
        with self._lock:
            self._last_refresh = 0.0

    def get_profile(self) -> dict[str, Any]:
        self.refresh()
        return deepcopy(self._cache["profile"])

    def get_margins(self) -> dict[str, Any]:
        self.refresh()
        return deepcopy(self._cache["margins"])

    def get_positions(self) -> list[dict[str, Any]]:
        self.refresh()
        return deepcopy(self._cache["positions"])

    def get_holdings(self) -> list[dict[str, Any]]:
        self.refresh()
        return deepcopy(self._cache["holdings"])

    # ------------------------------------------------------------------
    # Diagnostics
    # ------------------------------------------------------------------

    def get_cache_status(self) -> dict[str, Any]:
        """
        Diagnostic information.

        Useful for validators/debug endpoints.
        """

        age = time.time() - self._last_refresh

        return {
            "cache_enabled": True,
            "ttl_seconds": self.CACHE_SECONDS,
            "cache_age_seconds": round(age, 3),
            "cache_valid": self._cache_valid(),
            "last_refresh": self._last_refresh,
        }