"""Layer 1 Market Data Runtime for backend_v2.

Provides market data ingestion, normalization, caching, and distribution
via WebSocket connections to broker and frontend clients.

Modules:
- market_feed: Broker WebSocket connection and tick ingestion
- websocket: Frontend WebSocket connection management
- tick_normalizer: Broker tick to canonical schema conversion
- market_state: Central LIVE_QUOTES cache and validation
- market_cache: Cache service interface
- subscription_manager: Dynamic subscription management
- option_chain_service: Option chain contract and expiry lookup
"""

from .market_feed import WebsocketManager, websocket_manager
from .websocket import ClientWebsocketManager, client_ws_manager
from .tick_normalizer import TickNormalizer
from .market_state import (
    LIVE_QUOTES,
    MARKET_STATE_LOCK,
    TOKEN_SYMBOL_MAP,
    GLOBAL_STATE,
    update_live_quote,
    validate_tick,
    record_latency,
    get_latency_stats,
    cleanup_stale_quotes,
    dump_quotes,
)
from .market_cache import MarketCache, market_cache
from .subscription_manager import DynamicSubscriptionManager
from .option_chain_service import OptionChainService

__all__ = [
    "WebsocketManager",
    "websocket_manager",
    "ClientWebsocketManager",
    "client_ws_manager",
    "TickNormalizer",
    "LIVE_QUOTES",
    "MARKET_STATE_LOCK",
    "TOKEN_SYMBOL_MAP",
    "GLOBAL_STATE",
    "update_live_quote",
    "validate_tick",
    "record_latency",
    "get_latency_stats",
    "cleanup_stale_quotes",
    "dump_quotes",
    "MarketCache",
    "market_cache",
    "DynamicSubscriptionManager",
    "OptionChainService",
]
