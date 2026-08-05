"""Thin cache service layer for market data access.

Provides a clean interface to LIVE_QUOTES without duplication,
supporting basic cache operations: get, get_all, has, clear.
"""

import logging
from backend_v2.layer1_market.market_state import LIVE_QUOTES, MARKET_STATE_LOCK

logger = logging.getLogger(__name__)


class MarketCache:
    """Thin cache service providing interface to central LIVE_QUOTES.
    
    Does NOT duplicate LIVE_QUOTES; simply exposes access methods.
    """

    @staticmethod
    def get_quote(symbol: str) -> dict | None:
        """Get a quote by symbol or token.
        
        Args:
            symbol: Symbol name (str) or token (int)
            
        Returns:
            Quote dict if found, None otherwise
        """
        with MARKET_STATE_LOCK:
            return LIVE_QUOTES.get(symbol)

    @staticmethod
    def get_all_quotes() -> dict:
        """Get all quotes in LIVE_QUOTES.
        
        Returns:
            Dict of all quotes
        """
        with MARKET_STATE_LOCK:
            return dict(LIVE_QUOTES)

    @staticmethod
    def has_symbol(symbol: str) -> bool:
        """Check if a symbol has a cached quote.
        
        Args:
            symbol: Symbol name (str) or token (int)
            
        Returns:
            True if symbol is in cache, False otherwise
        """
        with MARKET_STATE_LOCK:
            return symbol in LIVE_QUOTES

    @staticmethod
    def get_symbols() -> list:
        """Get list of all symbols/tokens in cache.
        
        Returns:
            List of keys in LIVE_QUOTES
        """
        with MARKET_STATE_LOCK:
            return list(LIVE_QUOTES.keys())

    @staticmethod
    def get_count() -> int:
        """Get count of cached quotes.
        
        Returns:
            Number of entries in LIVE_QUOTES
        """
        with MARKET_STATE_LOCK:
            return len(LIVE_QUOTES)

    @staticmethod
    def clear():
        """Clear all quotes from cache.
        
        WARNING: This clears the central LIVE_QUOTES. Use with caution.
        """
        with MARKET_STATE_LOCK:
            LIVE_QUOTES.clear()
            logger.info("Market cache cleared")

    @staticmethod
    def get_quote_ltp(symbol: str) -> float | None:
        """Get LTP (last traded price) for a symbol.
        
        Args:
            symbol: Symbol name (str) or token (int)
            
        Returns:
            LTP value if found, None otherwise
        """
        with MARKET_STATE_LOCK:
            quote = LIVE_QUOTES.get(symbol)
            return quote.get("ltp") if quote else None

    @staticmethod
    def get_quote_volume(symbol: str) -> int | None:
        """Get volume for a symbol.
        
        Args:
            symbol: Symbol name (str) or token (int)
            
        Returns:
            Volume value if found, None otherwise
        """
        with MARKET_STATE_LOCK:
            quote = LIVE_QUOTES.get(symbol)
            return quote.get("volume") if quote else None

    @staticmethod
    def get_quote_oi(symbol: str) -> int | None:
        """Get open interest for a symbol.
        
        Args:
            symbol: Symbol name (str) or token (int)
            
        Returns:
            OI value if found, None otherwise
        """
        with MARKET_STATE_LOCK:
            quote = LIVE_QUOTES.get(symbol)
            return quote.get("oi") if quote else None


# Global cache service instance
market_cache = MarketCache()
