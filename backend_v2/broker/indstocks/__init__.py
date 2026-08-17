"""
ROMALA AI Trading — INDstocks Broker Adapter.

P3-5.2B foundation only.

No Layer 9 integration is performed here.
"""

from .client import INDstocksClient
from .auth import INDstocksAuth
from .market_data import INDstocksMarketData
from .portfolio import INDstocksPortfolio
from .instruments import INDstocksInstruments
from .orders import INDstocksOrders

__all__ = [
    "INDstocksClient",
    "INDstocksAuth",
    "INDstocksMarketData",
    "INDstocksPortfolio",
    "INDstocksInstruments",
    "INDstocksOrders",
]
