"""
Indstocks broker integration boundary.

PHASE 1 STATUS:
    Architecture and offline-safe lifecycle only.

NOT ENABLED:
    - REST requests
    - WebSocket connections
    - External subscriptions
    - Order execution
"""

from backend_v2.broker.indstocks.adapter import IndstocksBrokerAdapter
from backend_v2.broker.indstocks.auth import IndstocksAuth
from backend_v2.broker.indstocks.client import IndstocksClient
from backend_v2.broker.indstocks.config import IndstocksConfig
from backend_v2.broker.indstocks.market_data import IndstocksMarketData
from backend_v2.broker.indstocks.websocket import IndstocksWebSocket

__all__ = [
    "IndstocksBrokerAdapter",
    "IndstocksAuth",
    "IndstocksClient",
    "IndstocksConfig",
    "IndstocksMarketData",
    "IndstocksWebSocket",
]
