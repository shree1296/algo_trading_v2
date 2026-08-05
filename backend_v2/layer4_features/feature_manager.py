from datetime import datetime
import logging
from threading import RLock
import traceback
from typing import Any

from backend_v2.core.event_bus import event_bus
from backend_v2.core.underlying_registry import underlying_registry

logger = logging.getLogger(__name__)


class FeatureManager:
    """Orchestrates Layer 4 feature generation, caching, and event publication."""

    def __init__(self, bus: Any = None, feature_service: Any | None = None) -> None:
        self.bus = bus or event_bus
        self.feature_service = feature_service
        # New cache structure:
        # {
        #   underlying: {
        #       expiry: {
        #           option_symbol: feature_vector
        #       }
        #   }
        # }
        self._cache: dict[
            str,
            dict[str, dict[str, dict[str, Any]]]
        ] = {}
        self._lock = RLock()
        self._initialized = False
        self._subscription_count = 0
        self._features_generated = 0
        self._events_published = 0
        self._events_handled = 0
        self._events_dropped_no_service = 0
        self._last_symbol: str | None = None
        self._last_timestamp: str | None = None
        self._last_input_event: str | None = None
        self._last_error: str | None = None
        self.last_exception_type: str | None = None
        self.last_exception_message: str | None = None
        self.last_exception_traceback: str | None = None
        self.last_failed_symbol: str | None = None
        self.last_failed_event: str | None = None
        self._first_failure_logged = False
        self._market_snapshot_found = 0
        self._option_chain_found = 0
        self._market_regime_found = 0
        self._feature_vector_created = 0
        self._publish_attempted = 0
        self._publish_success = 0

    def set_feature_service(self, feature_service: Any) -> None:
        self.feature_service = feature_service

    def initialize(self) -> None:
        if self._initialized:
            return

        # IMPORTANT: avoid anonymous lambdas here.
        # Using lambdas creates a new function object each bootstrap(), which
        # makes EventBus idempotency-by-callback-identity impossible.
        def _tick_cb(payload: dict[str, Any] | None = None, **kwargs: Any) -> None:
            return self._handle_event("TICK_UPDATE_EVENT", payload, **kwargs)

        def _option_chain_cb(payload: dict[str, Any] | None = None, **kwargs: Any) -> None:
            return self._handle_event("OPTION_CHAIN_UPDATED_EVENT", payload, **kwargs)

        def _regime_cb(payload: dict[str, Any] | None = None, **kwargs: Any) -> None:
            return self._handle_event("REGIME_UPDATED_EVENT", payload, **kwargs)

        self.bus.subscribe("TICK_UPDATE_EVENT", _tick_cb)
        self.bus.subscribe("OPTION_CHAIN_UPDATED_EVENT", _option_chain_cb)
        self.bus.subscribe("REGIME_UPDATED_EVENT", _regime_cb)
        self._subscription_count = 3
        self._initialized = True

    def _enrich_vector(self, vector: dict[str, Any]) -> None:
        """Add registry metadata to the vector before publishing."""
        underlying = vector.get("underlying")
        if not underlying:
            return
        try:
            metadata = underlying_registry.get_metadata(underlying)
        except Exception:
            return

        existing_metadata = vector.get("metadata") or {}
        if not isinstance(existing_metadata, dict):
            existing_metadata = {}
        enriched = {
            "underlying_type": metadata.get("type"),
            "lot_size": metadata.get("lot_size"),
            "strike_step": metadata.get("strike_step"),
            "segment": metadata.get("option_segment"),
            "window": metadata.get("window"),
            "refresh_threshold": metadata.get("refresh_threshold"),
            "exchange_symbol": metadata.get("exchange_symbol"),
        }
        # Preserve contract identity fields already present (expiry/token/tradingsymbol).
        for key in ("expiry", "token", "tradingsymbol", "exchange"):
            if existing_metadata.get(key) is not None:
                enriched.setdefault(key, existing_metadata[key])
        vector["metadata"] = enriched

    def _handle_event(self, event_type: str, payload: dict[str, Any] | None = None, **kwargs) -> None:
        try:
            self._events_handled += 1
            self._last_input_event = event_type
            self._record_input_stage(event_type, payload, kwargs)
            if self.feature_service is None:
                self._events_dropped_no_service += 1
                return
            vectors = self.feature_service.process_event(event_type, payload)
            self._features_generated += len(vectors)
            self._feature_vector_created += len(vectors)
            for vector in vectors:
                underlying = vector.get("underlying")
                expiry = vector.get("expiry") or "CURRENT"
                option_symbol = vector.get("symbol")
                if underlying and option_symbol:
                    with self._lock:
                        self._cache.setdefault(underlying, {})
                        self._cache[underlying].setdefault(expiry, {})
                        self._cache[underlying][expiry][option_symbol] = vector

                self._last_symbol = vector.get("symbol") or vector.get("underlying")
                self._last_timestamp = vector.get("timestamp") or datetime.utcnow().isoformat()

                # Enrich with registry metadata before publishing
                self._enrich_vector(vector)

                self._publish_attempted += 1
                self.bus.publish_threadsafe("FEATURE_VECTOR_UPDATED_EVENT", vector)
                self._publish_success += 1
                self._events_published += 1
        except Exception as exc:
            self._last_error = "feature_manager_event_handling_failed"
            self.last_exception_type = type(exc).__name__
            self.last_exception_message = str(exc)
            self.last_exception_traceback = traceback.format_exc()
            self.last_failed_symbol = self._extract_symbol(payload, kwargs)
            self.last_failed_event = event_type
            if not self._first_failure_logged:
                self._first_failure_logged = True
                logger.exception(
                    "Layer4 feature manager failed while handling %s for symbol=%s",
                    event_type,
                    self.last_failed_symbol,
                )

    def _record_input_stage(self, event_type: str, payload: dict[str, Any] | None, kwargs: dict[str, Any]) -> None:
        data = payload if isinstance(payload, dict) else kwargs
        if not isinstance(data, dict):
            return
        if event_type == "TICK_UPDATE_EVENT" and (data.get("ltp") is not None or data.get("spot") is not None):
            self._market_snapshot_found += 1
        if event_type == "OPTION_CHAIN_UPDATED_EVENT" and (data.get("strikes") or data.get("chain")):
            self._option_chain_found += 1
        if data.get("market_regime") or data.get("regime"):
            self._market_regime_found += 1

    def _extract_symbol(self, payload: dict[str, Any] | None, kwargs: dict[str, Any]) -> str | None:
        if isinstance(payload, dict):
            return payload.get("symbol") or payload.get("underlying")
        return kwargs.get("symbol") or kwargs.get("underlying")

    def get_debug_diagnostics(self) -> dict[str, Any]:
        subscribers = getattr(self.bus, "subscribers", {})
        return {
            "feature_engine_initialized": self._initialized,
            "feature_engine_running": bool(self._initialized and self.feature_service is not None),
            "feature_engine_subscription_count": self._subscription_count,
            "event_bus_tick_subscribers": len(subscribers.get("TICK_UPDATE_EVENT", [])),
            "event_bus_option_chain_subscribers": len(subscribers.get("OPTION_CHAIN_UPDATED_EVENT", [])),
            "publisher_event_bus_id": id(self.bus),
            "feature_service_attached": self.feature_service is not None,
            "events_handled": self._events_handled,
            "events_dropped_no_service": self._events_dropped_no_service,
            "features_generated": self._features_generated,
            "events_published": self._events_published,
            "last_input_event": self._last_input_event,
            "last_symbol": self._last_symbol,
            "last_timestamp": self._last_timestamp,
            "last_error": self._last_error,
            "last_exception_type": self.last_exception_type,
            "last_exception_message": self.last_exception_message,
            "last_exception_traceback": self.last_exception_traceback,
            "last_failed_symbol": self.last_failed_symbol,
            "last_failed_event": self.last_failed_event,
            "market_snapshot_found": self._market_snapshot_found,
            "option_chain_found": self._option_chain_found,
            "market_regime_found": self._market_regime_found,
            "feature_vector_created": self._feature_vector_created,
            "publish_attempted": self._publish_attempted,
            "publish_success": self._publish_success,
        }

    def get_latest(self, underlying: str, expiry: str | None = None) -> dict[str, dict[str, Any]] | dict[str, dict[str, dict[str, Any]]]:
        """
        Retrieve cached feature vectors for a given underlying and optional expiry.

        Args:
            underlying: Canonical symbol (e.g., "NIFTY", "RELIANCE").
            expiry: Specific expiry date string, or None to return all expiries.

        Returns:
            If expiry is provided: dict[option_symbol, vector] for that expiry.
            If expiry is None: dict[expiry, dict[option_symbol, vector]] for all expiries.
        """
        with self._lock:
            chains = self._cache.get(underlying, {})
            if expiry is not None:
                return chains.get(expiry, {})
            return chains

    def get_option_vector(self, underlying: str, expiry: str, option_symbol: str) -> dict[str, Any] | None:
        """
        Retrieve the feature vector for a specific option contract.

        Args:
            underlying: Canonical symbol.
            expiry: Expiry date string.
            option_symbol: Trading symbol of the option contract (e.g., "NIFTY06AUG25000CE").

        Returns:
            The feature vector dict, or None if not found.
        """
        with self._lock:
            return (
                self._cache
                .get(underlying, {})
                .get(expiry, {})
                .get(option_symbol)
            )

    def get_all(self) -> dict[str, dict[str, dict[str, dict[str, Any]]]]:
        """
        Return a deep copy of the entire cache.

        Structure:
            {
                underlying: {
                    expiry: {
                        option_symbol: feature_vector
                    }
                }
            }
        """
        with self._lock:
            # Return a copy to avoid external mutation
            return {u: {e: dict(chain) for e, chain in exps.items()} for u, exps in self._cache.items()}


feature_manager = FeatureManager()