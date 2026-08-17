from __future__ import annotations

import asyncio
import json
import logging
import time
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from backend_v2.core.application_lifecycle import app_lifecycle
from backend_v2.core.event_bus import event_bus
from backend_v2.layer1_market.market_state import LIVE_QUOTES, MARKET_STATE_LOCK, LAST_KNOWN_QUOTES
from backend_v2.layer1_market.market_status_service import market_status_service

logger = logging.getLogger(__name__)


# ── Symbol normalisation: broker symbols → canonical names ─────────
# Now covers all six indices (NSE + BSE)
_SYMBOL_NORMALIZE = {
    # NSE
    "NIFTY": "NIFTY",
    "NIFTY 50": "NIFTY",

    "BANKNIFTY": "BANKNIFTY",
    "NIFTY BANK": "BANKNIFTY",

    "FINNIFTY": "FINNIFTY",
    "NIFTY FIN SERVICE": "FINNIFTY",

    "MIDCPNIFTY": "MIDCPNIFTY",
    "NIFTY MID SELECT": "MIDCPNIFTY",

    # BSE
    "SENSEX": "SENSEX",
    "BANKEX": "BANKEX",
}

# All symbols (canonical + raw) accepted by _on_tick()
INDEX_SYMBOLS = {
    "NIFTY",
    "NIFTY 50",

    "BANKNIFTY",
    "NIFTY BANK",

    "FINNIFTY",
    "NIFTY FIN SERVICE",

    "MIDCPNIFTY",
    "NIFTY MID SELECT",

    "SENSEX",
    "BANKEX",
}

# Tick coalescer flush interval (milliseconds).
# Ticks arrive at ~50-100ms from broker; we flush to frontend at this rate.
_COALESCE_FLUSH_MS = 40  # 40ms => ~25 FPS, well under 100ms budget


# ── Lookup keys for snapshot fallback (canonical symbol → possible keys) ──
_SNAPSHOT_LOOKUP_KEYS = {
    "NIFTY": ["NIFTY", "NIFTY 50", 256265, "256265"],
    "BANKNIFTY": ["BANKNIFTY", "NIFTY BANK", 260105, "260105"],
    "FINNIFTY": ["FINNIFTY", "NIFTY FIN SERVICE", 257545, "257545"],
    "MIDCPNIFTY": ["MIDCPNIFTY", "NIFTY MID SELECT", 288009, "288009"],
    "SENSEX": ["SENSEX", 265, "265"],
    "BANKEX": ["BANKEX", "BSE INDEX BANKEX", 274441, "274441"],
}


def _resolve_snapshot_quote(symbol: str) -> dict[str, Any]:
    """Return the best available quote for snapshot delivery.

    Prefers the live quote cache, then the persistent LAST_KNOWN_QUOTES fallback.
    This keeps the dashboard informative during market closures or temporary feed gaps.

    Handles multiple key variants since KiteConnect stores index data under
    CSV trading symbol names (e.g. 'NIFTY 50' instead of 'NIFTY').
    """
    lookup_keys = _SNAPSHOT_LOOKUP_KEYS.get(symbol, [symbol])

    with MARKET_STATE_LOCK:
        live_quote = None
        for key in lookup_keys:
            q = LIVE_QUOTES.get(key)
            if isinstance(q, dict) and q:
                if q.get("ltp") is not None or q.get("last_price") is not None:
                    live_quote = q
                    break

        if isinstance(live_quote, dict) and live_quote:
            return dict(live_quote)

        # Fall back to LAST_KNOWN_QUOTES with same multi-key lookup
        persisted_quote = None
        for key in lookup_keys:
            q = LAST_KNOWN_QUOTES.get(key)
            if isinstance(q, dict) and q:
                if q.get("ltp") is not None or q.get("last_price") is not None:
                    persisted_quote = q
                    break

        if isinstance(persisted_quote, dict) and persisted_quote:
            return dict(persisted_quote)

    return {}


def _resolve_market_status_quote() -> dict[str, Any]:
    """Return index quotes using MarketStatusService hybrid fallback chain.

    Priority: LIVE_QUOTES -> REST Quote -> Snapshot -> None
    Same fallback chain used by dashboard_header endpoint.
    Now returns all six indices (NIFTY, BANKNIFTY, SENSEX, FINNIFTY, MIDCPNIFTY, BANKEX).
    """
    status = market_status_service.get_market_status()
    ts = status.get("quote_timestamp")
    now = time.time()

    symbol_map = {
        "NIFTY": status.get("nifty"),
        "BANKNIFTY": status.get("banknifty"),
        "SENSEX": status.get("sensex"),
        "FINNIFTY": status.get("finnifty"),
        "MIDCPNIFTY": status.get("midcpnifty"),
        "BANKEX": status.get("bankex"),
    }

    result = {}
    for symbol, value in symbol_map.items():
        if value is None:
            continue
        result[symbol] = {
            "ltp": value,
            "volume": 0,
            "oi": 0,
            "timestamp": ts or now,
            "received_ts": now,
        }
    return result


class IndexWebSocketHandler:
    """High-performance WebSocket handler for index tick streaming.

    Dedicated to NIFTY/BANKNIFTY only -- no option chain data in the tick path.
    Sends compact JSON payloads with end-to-end latency tracking.

    Uses a tick coalescer: individual TICK_UPDATE_EVENT callbacks write the
    latest tick for each symbol into a shared buffer. A periodic flush coroutine
    drains the buffer and broadcasts the latest value to all connected clients.
    This prevents overwhelming the asyncio event loop with one send per tick
    when there are many symbols or clients.

    Also subscribes to OPTION_CHAIN_UPDATED_EVENT to push real-time analytics
    (PCR, sentiment, max pain, regime) and option chain data through the same
    WebSocket connection -- eliminating the need for HTTP polling on the frontend.
    """

    def __init__(self, event_bus_instance: Any | None = None) -> None:
        self.event_bus = event_bus_instance or event_bus
        self._connections: set[WebSocket] = set()
        self._callback = None
        self._option_chain_callback = None
        self._heartbeat_interval = 10.0
        # Coalescer state
        self._coalesced_ticks: dict[str, dict] = {}
        self._coalesced_analytics: dict[str, dict] = {}
        self._coalesced_option_chain: dict[str, dict] = {}
        self._flush_task: asyncio.Task | None = None
        self._coalesce_lock = asyncio.Lock()
        self._send_locks: dict[WebSocket, asyncio.Lock] = {}
        app_lifecycle.register(self)

    def start(self) -> None:
        return None

    def _get_send_lock(self, websocket: WebSocket) -> asyncio.Lock:
        lock = self._send_locks.get(websocket)
        if lock is None:
            lock = asyncio.Lock()
            self._send_locks[websocket] = lock
        return lock

    async def _send_json(self, websocket: WebSocket, payload: Any) -> None:
        async with self._get_send_lock(websocket):
            await websocket.send_json(payload)

    def stop(self) -> None:
        for ws in list(self._connections):
            try:
                ws.close(code=1001)
            except Exception:
                logger.exception("P3-1: suppressed exception in websocket_compat.py:198 function=<module>")
        self._connections.clear()
        if self._flush_task is not None and not self._flush_task.done():
            self._flush_task.cancel()
        if self._option_chain_callback is not None:
            try:
                self.event_bus.unsubscribe("OPTION_CHAIN_UPDATED_EVENT", self._option_chain_callback)
            except Exception:
                logger.exception("P3-1: suppressed exception in websocket_compat.py:206 function=<module>")
            self._option_chain_callback = None

    async def _flush_loop(self) -> None:
        """Periodically flush coalesced data to all connected clients."""
        try:
            while not app_lifecycle.shutdown_event.is_set():
                await asyncio.sleep(_COALESCE_FLUSH_MS / 1000.0)
                await self._flush_coalesced()
        except asyncio.CancelledError:
            await self._flush_coalesced()
            raise

    async def _flush_coalesced(self) -> None:
        """Drain the coalesced buffers and broadcast the latest to all clients."""
        async with self._coalesce_lock:
            has_ticks = bool(self._coalesced_ticks)
            has_analytics = bool(self._coalesced_analytics)
            has_chain = bool(self._coalesced_option_chain)

            if not has_ticks and not has_analytics and not has_chain:
                return

            tick_batch = self._coalesced_ticks
            analytics_batch = self._coalesced_analytics
            chain_batch = self._coalesced_option_chain
            self._coalesced_ticks = {}
            self._coalesced_analytics = {}
            self._coalesced_option_chain = {}

        now = time.time()
        dead = []

        dead_connections: list[WebSocket] = []

        async def _send_to_ws(ws: WebSocket) -> None:
            try:
                for symbol, tick_data in tick_batch.items():
                    await self._send_json(ws, {
                        "type": "tick",
                        "symbol": symbol,
                        "data": tick_data,
                        "server_ts": now,
                    })

                for symbol, analytics_data in analytics_batch.items():
                    await self._send_json(ws, {
                        "type": "analytics_update",
                        "symbol": symbol,
                        "data": analytics_data,
                        "server_ts": now,
                    })

                for symbol, chain_data in chain_batch.items():
                    await self._send_json(ws, {
                        "type": "option_chain_update",
                        "symbol": symbol,
                        "data": chain_data,
                        "server_ts": now,
                    })
            except Exception:
                dead_connections.append(ws)

        await asyncio.gather(*[_send_to_ws(ws) for ws in list(self._connections)], return_exceptions=True)

        for ws in dead_connections:
            self._connections.discard(ws)

    async def handle_connection(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections.add(websocket)

        if self._callback is None:
            self._callback = self._on_tick
            self.event_bus.subscribe("TICK_UPDATE_EVENT", self._callback)

        if self._option_chain_callback is None:
            self._option_chain_callback = self._on_option_chain_update
            self.event_bus.subscribe("OPTION_CHAIN_UPDATED_EVENT", self._option_chain_callback)

        if self._flush_task is None or self._flush_task.done():
            self._flush_task = asyncio.create_task(self._flush_loop())

        await self._send_snapshot(websocket)

        heartbeat_task = asyncio.create_task(self._heartbeat_loop(websocket))
        try:
            while not app_lifecycle.shutdown_event.is_set():
                try:
                    await asyncio.wait_for(websocket.receive_text(), timeout=1.0)
                except asyncio.TimeoutError:
                    continue
        except WebSocketDisconnect:
            logger.info("Index WebSocket disconnected")
        except Exception as exc:
            logger.exception("Index WebSocket error: %s", exc)
        finally:
            heartbeat_task.cancel()
            self._connections.discard(websocket)
            self._send_locks.pop(websocket, None)
            if not self._connections and self._callback is not None:
                self.event_bus.unsubscribe("TICK_UPDATE_EVENT", self._callback)
                self._callback = None
            if not self._connections and self._option_chain_callback is not None:
                try:
                    self.event_bus.unsubscribe("OPTION_CHAIN_UPDATED_EVENT", self._option_chain_callback)
                except Exception:
                    logger.exception("P3-1: suppressed exception in websocket_compat.py:313 function=<module>")
                self._option_chain_callback = None

    async def _send_snapshot(self, websocket: WebSocket) -> None:
        """Send current index snapshot from LIVE_QUOTES on connect.

        Uses MarketStatusService hybrid fallback chain (LIVE -> REST -> Snapshot -> None)
        so the frontend gets data even during market closures or WebSocket gaps.

        Includes analytics (PCR, sentiment, max pain, regime) and option chain
        data from the analytics service cache -- so the frontend gets everything
        immediately on connect.
        """
        # Use MarketStatusService for index quotes (has full LIVE/REST/SNAPSHOT fallback)
        quotes = _resolve_market_status_quote()
        nifty = quotes.get("NIFTY", {})
        banknifty = quotes.get("BANKNIFTY", {})

        # If MarketStatusService returned nothing, fall back to direct lookup
        if not nifty:
            nifty = _resolve_snapshot_quote("NIFTY")
        if not banknifty:
            banknifty = _resolve_snapshot_quote("BANKNIFTY")

        # Fetch analytics + option chain data from cache or disk fallback
        nifty_analytics = None
        banknifty_analytics = None
        nifty_chain = None
        banknifty_chain = None
        try:
            from backend_v2.core.dependencies import get_option_chain_manager
            from backend_v2.api.option_chain_router import _load_disk_snapshot_fallback

            mgr = get_option_chain_manager()
            cache = {}
            if mgr and hasattr(mgr, 'analytics_service'):
                cache = mgr.analytics_service.option_chain_cache

            def _extract_analytics(snapshot: dict) -> dict:
                return {
                    "pcr": snapshot.get("pcr"),
                    "max_pain": snapshot.get("max_pain"),
                    "sentiment": snapshot.get("pcr_sentiment") or snapshot.get("flow_bias") or "NEUTRAL",
                    "regime": snapshot.get("expiry_state") or "STABLE",
                    "chain_quality": snapshot.get("chain_quality", {}),
                    "atm": snapshot.get("atm", 0),
                    "spot": snapshot.get("spot", 0),
                    "expiry": snapshot.get("expiry"),
                }

            def _extract_chain(snapshot: dict) -> dict:
                return {
                    "atm": snapshot.get("atm", 0),
                    "spot": snapshot.get("spot", 0),
                    "pcr": snapshot.get("pcr"),
                    "max_pain": snapshot.get("max_pain"),
                    "expiry": snapshot.get("expiry"),
                    "chain": snapshot.get("chain", []),
                }

            def _get_spot_from_quotes(symbol: str) -> float | None:
                """Get spot from LIVE_QUOTES or LAST_KNOWN_QUOTES with multi-key lookup."""
                lookup_keys = _SNAPSHOT_LOOKUP_KEYS.get(symbol, [symbol])
                with MARKET_STATE_LOCK:
                    q = None
                    for key in lookup_keys:
                        q = LIVE_QUOTES.get(key) or LAST_KNOWN_QUOTES.get(key) or {}
                        if q and isinstance(q, dict) and (q.get("ltp") or q.get("last_price")):
                            break
                    if not q:
                        q = {}
                ltp = q.get("ltp")
                if ltp is not None:
                    try:
                        return float(ltp)
                    except (TypeError, ValueError):
                        pass
                return None

            # -- NIFTY --
            nifty_cache = cache.get("NIFTY") if cache else None
            if nifty_cache and isinstance(nifty_cache, dict) and nifty_cache.get("chain"):
                nifty_analytics = _extract_analytics(nifty_cache)
                nifty_chain = _extract_chain(nifty_cache)
            else:
                # Fallback: try disk snapshot
                disk = _load_disk_snapshot_fallback("NIFTY", None)
                if disk and isinstance(disk, dict) and disk.get("chain"):
                    disk_spot = _get_spot_from_quotes("NIFTY") or disk.get("ltp") or disk.get("spot", 0)
                    disk["spot"] = disk_spot
                    nifty_analytics = _extract_analytics(disk)
                    nifty_chain = _extract_chain(disk)

            # -- BANKNIFTY --
            banknifty_cache = cache.get("BANKNIFTY") if cache else None
            if banknifty_cache and isinstance(banknifty_cache, dict) and banknifty_cache.get("chain"):
                banknifty_analytics = _extract_analytics(banknifty_cache)
                banknifty_chain = _extract_chain(banknifty_cache)
            else:
                # Fallback: try disk snapshot
                disk = _load_disk_snapshot_fallback("BANKNIFTY", None)
                if disk and isinstance(disk, dict) and disk.get("chain"):
                    disk_spot = _get_spot_from_quotes("BANKNIFTY") or disk.get("ltp") or disk.get("spot", 0)
                    disk["spot"] = disk_spot
                    banknifty_analytics = _extract_analytics(disk)
                    banknifty_chain = _extract_chain(disk)

        except Exception as exc:
            logger.debug("Option chain cache unavailable for snapshot, sending tick-only: %s", exc)

        snapshot = {
            "type": "snapshot",
            "timestamp": time.time(),
            # ── Dynamic indices: all six from quotes ────────────
            "indices": {
                symbol: self._extract_tick(quote)
                for symbol, quote in quotes.items()
            },
            "analytics": {
                "NIFTY": nifty_analytics,
                "BANKNIFTY": banknifty_analytics,
            },
            "option_chains": {
                "NIFTY": nifty_chain,
                "BANKNIFTY": banknifty_chain,
            },
        }
        try:
            await self._send_json(websocket, snapshot)
        except Exception:
            logger.exception("P3-1: suppressed exception in websocket_compat.py:443 function=<module>")

    def _extract_tick(self, quote: dict | None) -> dict:
        """Extract compact tick data from a LIVE_QUOTES entry."""
        if not quote:
            return {}
        ltp = quote.get("ltp") or quote.get("last_price")
        if not ltp or float(ltp) <= 0:
            return {}
        return {
            "ltp": float(ltp),
            "volume": quote.get("volume", 0),
            "oi": quote.get("oi", 0),
            "timestamp": quote.get("timestamp") or quote.get("event_timestamp") or time.time(),
            "received_ts": quote.get("received_timestamp"),
        }

    async def _broadcast_tick(self, symbol: str, tick_data: dict) -> None:
        """Broadcast a compact tick payload to all connected clients."""
        envelope = {
            "type": "tick",
            "symbol": symbol,
            "data": tick_data,
            "server_ts": time.time(),
        }
        dead = []
        for ws in list(self._connections):
            try:
                await self._send_json(ws, envelope)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self._connections.discard(ws)

    async def _on_tick(self, **kwargs: Any) -> None:
        """Event bus callback -- filters for NIFTY/BANKNIFTY only."""
        if not self._connections:
            return

        symbol = str(kwargs.get("symbol", ""))
        if symbol not in INDEX_SYMBOLS:
            return

        ltp = kwargs.get("ltp")
        if ltp is None:
            return

        tick_data = {
            "ltp": float(ltp),
            "volume": kwargs.get("volume", 0),
            "oi": kwargs.get("oi", 0),
            "timestamp": kwargs.get("timestamp") or time.time(),
        }
        # Normalize CSV trading symbol variants (e.g. "NIFTY 50" -> "NIFTY")
        # so the frontend receives the canonical symbol name
        canonical_symbol = _SYMBOL_NORMALIZE.get(symbol, symbol)
        async with self._coalesce_lock:
            self._coalesced_ticks[canonical_symbol] = tick_data

    async def _on_option_chain_update(self, payload: Any = None, **kwargs) -> None:
        """Event bus callback -- coalesces analytics + chain data for the index stream."""
        if not self._connections:
            return
        if payload is None:
            payload = kwargs

        if not isinstance(payload, dict):
            return

        symbol = str(payload.get("symbol") or payload.get("symbol", "NIFTY"))
        if symbol not in INDEX_SYMBOLS:
            return

        analytics = {
            "pcr": payload.get("pcr"),
            "max_pain": payload.get("max_pain"),
            "sentiment": payload.get("pcr_sentiment") or payload.get("flow_bias") or "NEUTRAL",
            "regime": payload.get("expiry_state") or "STABLE",
            "chain_quality": payload.get("chain_quality", {}),
            "atm": payload.get("atm", 0),
            "spot": payload.get("spot", 0),
            "expiry": payload.get("expiry"),
        }

        chain = payload.get("chain", [])
        option_chain = {
            "atm": payload.get("atm", 0),
            "spot": payload.get("spot", 0),
            "pcr": payload.get("pcr"),
            "max_pain": payload.get("max_pain"),
            "expiry": payload.get("expiry"),
            "chain": chain,
        }

        async with self._coalesce_lock:
            self._coalesced_analytics[symbol] = analytics
            if chain:
                self._coalesced_option_chain[symbol] = option_chain

    async def _heartbeat_loop(self, websocket: WebSocket) -> None:
        """Periodic heartbeat to keep the connection alive."""
        try:
            while not app_lifecycle.shutdown_event.is_set():
                await asyncio.sleep(self._heartbeat_interval)
                try:
                    with MARKET_STATE_LOCK:
                        nifty_quote = LIVE_QUOTES.get("NIFTY")
                        banknifty_quote = LIVE_QUOTES.get("BANKNIFTY")
                    has_any_data = bool(nifty_quote or banknifty_quote)
                    now = time.time()
                    await self._send_json(websocket, {
                        "type": "heartbeat",
                        "server_ts": now,
                        "status": "LIVE" if has_any_data else "DATA",
                        "connection": "connected",
                        "market_open": has_any_data,
                    })
                except Exception:
                    break
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("P3-1: suppressed exception in websocket_compat.py:565 function=<module>")


INDEX_WS_HANDLER = IndexWebSocketHandler()


class OptionChainWebSocketHandler:
    """WebSocket handler for streaming option chain updates."""

    def __init__(self, event_bus_instance: Any | None = None) -> None:
        self.event_bus = event_bus_instance or event_bus
        self._connections: set[WebSocket] = set()
        self._callback = None
        self._heartbeat_interval = 10.0
        self._send_locks: dict[WebSocket, asyncio.Lock] = {}
        app_lifecycle.register(self)

    def start(self) -> None:
        return None

    def _get_send_lock(self, websocket: WebSocket) -> asyncio.Lock:
        lock = self._send_locks.get(websocket)
        if lock is None:
            lock = asyncio.Lock()
            self._send_locks[websocket] = lock
        return lock

    async def _send_json(self, websocket: WebSocket, payload: Any) -> None:
        async with self._get_send_lock(websocket):
            await websocket.send_json(payload)

    def stop(self) -> None:
        for ws in list(self._connections):
            try:
                ws.close(code=1001)
            except Exception:
                logger.exception("P3-1: suppressed exception in websocket_compat.py:601 function=<module>")
        self._connections.clear()

    async def handle_connection(self, websocket: WebSocket, symbol: str = "NIFTY") -> None:
        await websocket.accept()
        self._connections.add(websocket)

        if self._callback is None:
            self._callback = self._on_option_chain_update
            self.event_bus.subscribe("OPTION_CHAIN_UPDATED_EVENT", self._callback)

        await self._send_snapshot(websocket)

        heartbeat_task = asyncio.create_task(self._heartbeat_loop(websocket))
        try:
            while not app_lifecycle.shutdown_event.is_set():
                try:
                    msg = await asyncio.wait_for(websocket.receive_text(), timeout=1.0)
                    try:
                        req = json.loads(msg)
                        if req.get("action") == "subscribe" and req.get("symbol"):
                            pass
                    except Exception:
                        logger.exception("P3-1: suppressed exception in websocket_compat.py:624 function=<module>")
                except asyncio.TimeoutError:
                    continue
        except WebSocketDisconnect:
            logger.info("Option chain WebSocket disconnected")
        except Exception as exc:
            logger.exception("Option chain WebSocket error: %s", exc)
        finally:
            heartbeat_task.cancel()
            self._connections.discard(websocket)
            self._send_locks.pop(websocket, None)
            if not self._connections and self._callback is not None:
                self.event_bus.unsubscribe("OPTION_CHAIN_UPDATED_EVENT", self._callback)
                self._callback = None

    async def _send_snapshot(self, websocket: WebSocket) -> None:
        """Send current option chain snapshot from cache."""
        try:
            from backend_v2.core.dependencies import get_option_chain_manager
            mgr = get_option_chain_manager()
            if mgr and hasattr(mgr, 'analytics_service'):
                cache = mgr.analytics_service.option_chain_cache
                snapshot = {
                    "type": "snapshot",
                    "timestamp": time.time(),
                    "NIFTY": self._extract_chain(cache.get("NIFTY")),
                    "BANKNIFTY": self._extract_chain(cache.get("BANKNIFTY")),
                }
                await self._send_json(websocket, snapshot)
        except Exception:
            logger.exception("P3-1: suppressed exception in websocket_compat.py:654 function=<module>")

    def _extract_chain(self, snapshot: dict | None) -> dict:
        if not snapshot or not isinstance(snapshot, dict):
            return {"symbol": "", "atm": 0, "spot": 0, "pcr": None, "max_pain": None, "chain": [], "expiry": None}
        symbol = snapshot.get("symbol", "")
        return {
            "symbol": symbol,
            "atm": snapshot.get("atm", 0),
            "spot": snapshot.get("spot", 0),
            "pcr": snapshot.get("pcr"),
            "max_pain": snapshot.get("max_pain"),
            "chain": snapshot.get("chain", []),
            "expiry": snapshot.get("expiry"),
        }

    async def _broadcast_chain(self, snapshot: dict) -> None:
        envelope = {
            "type": "option_chain_update",
            "timestamp": time.time(),
            **snapshot,
        }
        dead_connections: list[WebSocket] = []

        async def _send_to_ws(ws: WebSocket) -> None:
            try:
                await self._send_json(ws, envelope)
            except Exception:
                dead_connections.append(ws)

        await asyncio.gather(*[_send_to_ws(ws) for ws in list(self._connections)], return_exceptions=True)
        for ws in dead_connections:
            self._connections.discard(ws)

    async def _on_option_chain_update(self, payload: Any = None, **kwargs) -> None:
        if not self._connections:
            return
        if payload is None:
            payload = kwargs

        chain = payload.get("chain", []) if isinstance(payload, dict) else []
        if not chain:
            return

        await self._broadcast_chain({
            "chain": chain,
            "atm": payload.get("atm", 0),
            "spot": payload.get("spot", 0),
            "pcr": payload.get("pcr"),
            "max_pain": payload.get("max_pain"),
            "expiry": payload.get("expiry"),
        })

    async def _heartbeat_loop(self, websocket: WebSocket) -> None:
        try:
            while not app_lifecycle.shutdown_event.is_set():
                await asyncio.sleep(self._heartbeat_interval)
                try:
                    await self._send_json(websocket, {
                        "type": "heartbeat",
                        "server_ts": time.time(),
                    })
                except Exception:
                    break
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("P3-1: suppressed exception in websocket_compat.py:721 function=<module>")


OPTION_CHAIN_WS_HANDLER = OptionChainWebSocketHandler()


class LegacyWebSocketCompatibilityAdapter:
    """Thin adapter for legacy websocket routes using backend_v2 event bus."""

    def __init__(self, event_bus_instance: Any | None = None) -> None:
        self.event_bus = event_bus_instance or event_bus
        self._subscriptions: dict[tuple[str, str], Any] = {}
        self._connections: dict[str, set[WebSocket]] = defaultdict(set)
        self._heartbeat_interval = 30.0
        self._send_locks: dict[WebSocket, asyncio.Lock] = {}
        app_lifecycle.register(self)

    def start(self) -> None:
        return None

    def _get_send_lock(self, websocket: WebSocket) -> asyncio.Lock:
        lock = self._send_locks.get(websocket)
        if lock is None:
            lock = asyncio.Lock()
            self._send_locks[websocket] = lock
        return lock

    async def _send_json(self, websocket: WebSocket, payload: Any) -> None:
        async with self._get_send_lock(websocket):
            await websocket.send_json(payload)

    def stop(self) -> None:
        for websocket_set in self._connections.values():
            for websocket in list(websocket_set):
                try:
                    if not websocket.client_state.name == "DISCONNECTED":
                        websocket.close(code=1001)
                except Exception:
                    logger.exception("P3-1: suppressed exception in websocket_compat.py:759 function=<module>")
        self._connections.clear()

    async def handle_connection(self, websocket: WebSocket, stream_name: str, event_types: list[str]) -> None:
        await websocket.accept()
        self._connections[stream_name].add(websocket)

        async def _dispatch(payload: Any = None, **kwargs: Any) -> None:
            await self._send_payload(websocket, stream_name, event_types[0], payload=payload, **kwargs)

        for event_type in event_types:
            callback = self._build_callback(websocket, stream_name, event_type)
            self.event_bus.subscribe(event_type, callback)
            self._subscriptions[(stream_name, event_type)] = callback

        await self._send_payload(websocket, stream_name, "connection_established", payload={"stream": stream_name})

        heartbeat_task = asyncio.create_task(self._heartbeat_loop(websocket, stream_name))
        try:
            while not app_lifecycle.shutdown_event.is_set():
                try:
                    await asyncio.wait_for(websocket.receive_text(), timeout=1.0)
                except asyncio.TimeoutError:
                    continue
        except WebSocketDisconnect:
            logger.info("WebSocket disconnected for %s", stream_name)
        except Exception as exc:
            logger.exception("WebSocket error for %s: %s", stream_name, exc)
        finally:
            heartbeat_task.cancel()
            self._connections[stream_name].discard(websocket)
            self._send_locks.pop(websocket, None)
            for event_type in event_types:
                callback = self._subscriptions.pop((stream_name, event_type), None)
                if callback is not None:
                    self.event_bus.unsubscribe(event_type, callback)

    def _build_callback(self, websocket: WebSocket, stream_name: str, event_type: str):
        async def _callback(payload: Any = None, **kwargs: Any) -> None:
            await self._send_payload(websocket, stream_name, event_type, payload=payload, **kwargs)

        return _callback

    async def _send_payload(self, websocket: WebSocket, stream_name: str, event_type: str, payload: Any = None, **kwargs: Any) -> None:
        envelope = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event_type": event_type,
            "layer": "api",
            "payload": payload if payload is not None else kwargs,
            "correlation_id": kwargs.get("correlation_id"),
            "version": 1,
            "stream": stream_name,
        }
        try:
            await self._send_json(websocket, envelope)
        except Exception:
            logger.debug("Failed to send websocket payload for %s", stream_name)

    async def _heartbeat_loop(self, websocket: WebSocket, stream_name: str) -> None:
        try:
            while not app_lifecycle.shutdown_event.is_set():
                await asyncio.sleep(self._heartbeat_interval)
        except Exception as exc:  # pragma: no cover - defensive logging
            logger.exception("Heartbeat failed for %s: %s", stream_name, exc)


router = APIRouter()
adapter = LegacyWebSocketCompatibilityAdapter()


@router.websocket("/market-stream")
async def market_stream(websocket: WebSocket) -> None:
    await adapter.handle_connection(websocket, "market", ["TICK_UPDATE_EVENT"])


@router.websocket("/sim-stream")
async def sim_stream(websocket: WebSocket) -> None:
    await adapter.handle_connection(websocket, "signals", ["SIGNAL_GENERATED_EVENT"])


@router.websocket("/api/v1/ws/market")
async def market_stream_v1(websocket: WebSocket) -> None:
    await adapter.handle_connection(websocket, "market", ["TICK_UPDATE_EVENT"])


@router.websocket("/api/v1/ws/signals")
async def signals_stream_v1(websocket: WebSocket) -> None:
    await adapter.handle_connection(websocket, "signals", ["SIGNAL_GENERATED_EVENT"])


@router.websocket("/api/v1/ws/scanner")
async def scanner_stream_v1(websocket: WebSocket) -> None:
    # Scanner stream: Layer5-owned events only.
    await adapter.handle_connection(
        websocket,
        "scanner",
        [
            "SCANNER_PROGRESS_EVENT",
            "SCANNER_STAGE_EVENT",
            "SCANNER_REJECT_EVENT",
            "SCANNER_CANDIDATE_EVENT",
        ],
    )


@router.websocket("/api/v1/ws/option-chain")
async def option_chain_stream(websocket: WebSocket) -> None:
    """WebSocket endpoint for streaming option chain updates.

    Subscribes to OPTION_CHAIN_UPDATED_EVENT and pushes full option chain
    snapshots (CE/PE LTP, OI, volume for all strikes) to connected clients
    whenever the option chain is rebuilt by AnalyticsService.

    Message types:
      - snapshot: Full option chain for NIFTY + BANKNIFTY on connect
      - option_chain_update: Incremental chain update (one index at a time)
      - heartbeat: Server keepalive (every 10s)

    Usage:
        const ws = new WebSocket("ws://localhost:8000/api/v1/ws/option-chain");
        ws.onmessage = (e) => {
            const msg = JSON.parse(e.data);
            if (msg.type === "option_chain_update") {
                // msg.chain = [{strike, ce_ltp, ce_oi, ce_volume, pe_ltp, pe_oi, pe_volume}, ...]
                // msg.atm = 24800
                // msg.spot = 24812.45
                // msg.pcr = 0.85
                // msg.expiry = "2024-07-25"
            }
        };
    """
    await OPTION_CHAIN_WS_HANDLER.handle_connection(websocket)


@router.websocket("/api/v1/ws/index-stream")
async def index_stream(websocket: WebSocket) -> None:
    """High-performance index streaming WebSocket for NIFTY/BANKNIFTY.

    Dedicated endpoint that pushes only index tick data (ltp, volume, oi)
    with compact JSON payloads -- no option chain overhead.
    Delivers updates with <100ms end-to-end latency target.

    Message types:
      - snapshot: Initial state on connect (full index snapshot)
      - tick: Real-time index tick update (single index)
      - heartbeat: Server keepalive (every 10s)

    Usage:
        const ws = new WebSocket("ws://localhost:8000/api/v1/ws/index-stream");
        ws.onmessage = (e) => {
            const msg = JSON.parse(e.data);
            if (msg.type === "tick") {
                // msg.symbol = "NIFTY" | "BANKNIFTY"
                // msg.data.ltp = 24812.45
            }
        };
    """
    await INDEX_WS_HANDLER.handle_connection(websocket)