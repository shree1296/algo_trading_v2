# Legacy Option Chain Modules

This document contains legacy implementations extracted from the `backend` package for reference.

---

## 1) Legacy websocket tick handler
File: backend/data/websocket_manager.py

```python
import asyncio
import concurrent.futures
import logging
import threading
import time
from kiteconnect import KiteTicker
from fastapi import WebSocket
from backend.core.market_state import update_live_quote, TOKEN_SYMBOL_MAP, LIVE_QUOTES
from backend.core.tick_normalizer import TickNormalizer
from backend.broker.zerodha.kite_client import KiteClient
from backend.broker.zerodha.session_manager import SessionManager
from backend.config.settings import settings

logger = logging.getLogger(__name__)

class ClientWebsocketManager:
	"""
	Manages active frontend WebSocket connections and handles broadcasting.
	"""
	def __init__(self):
		self.clients: list[WebSocket] = []

	def get_count(self) -> int:
		return len(self.clients)

	async def broadcast(self, data: dict):
		for client in self.clients[:]:
			try:
				await client.send_json(data)
			except Exception:
				if client in self.clients:
					self.clients.remove(client)

client_ws_manager = ClientWebsocketManager()

class WebsocketManager:
	"""
	Manages WebSocket connection to the broker and updates LIVE_QUOTES directly.
	"""
	def __init__(self):
		self.kite_client = None
		self.subscriptions = set()
		self.running = False
		self.ticker = None
		# Layer 1: Runtime health tracking
		self.last_tick_time: float | None = None
		self.reconnect_count: int = 0
		self.ticks_received: int = 0

	def _validate_kite_profile(self, kite_client: KiteClient, timeout: float = 5.0):
		"""Validate the active Zerodha session without blocking startup indefinitely."""
		with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
			future = executor.submit(kite_client.get_profile)
			try:
				return future.result(timeout=timeout)
			except concurrent.futures.TimeoutError:
				raise Exception("Zerodha profile validation timed out")

	def start(self):
		session = SessionManager.load_session()
		if not session:
			logger.error("❌ No active Zerodha session found. WebSocket cannot start.")
			return

		# Validate token early to avoid running ticker with invalid/expired access_token
		access_token = session.get("access_token")
		if not access_token:
			logger.error("❌ Zerodha session found but access_token missing/empty.")
			SessionManager.clear_session()
			return

		# Diagnostic logs for debugging (do not log secrets)
		logger.debug("DEBUG: Using KITE_API_KEY=%s (masked)", settings.KITE_API_KEY[:4] + "...")
		logger.debug("DEBUG: ACCESS_TOKEN present: %s", bool(access_token))

		try:
			# Lightweight validation via Kite Connect profile endpoint
			# If it fails, the access_token is invalid/expired.
			from backend.broker.zerodha.kite_client import KiteClient
			kc = KiteClient()
			self.kite_client = kc
			self._validate_kite_profile(kc)
		except Exception as e:
			logger.error(f"❌ Zerodha access token validation failed: {e}")
			try:
				SessionManager.clear_session()
			except Exception:
				pass
			logger.error("🚨 Cleared invalid Zerodha session. Re-login required.")
			return

		logger.info("🚀 Initializing KiteTicker...")
		self.ticker = KiteTicker(settings.KITE_API_KEY, access_token)

		# Assign callbacks
		self.ticker.on_ticks = self._on_ticks
		self.ticker.on_connect = self._on_connect
		self.ticker.on_error = self._on_error
		self.ticker.on_close = self._on_close

		# Establish broker websocket connection on a worker thread so FastAPI startup does not block
		threading.Thread(
			target=self.ticker.connect,
			kwargs={"threaded": True},
			daemon=True,
			name="KiteTickerConnectThread",
		).start()
		self.running = True

		logger.info(
			f"Current buffered subscriptions = "
			f"{len(self.subscriptions)}"
		)
		logger.info("✅ WebSocket Manager Started (Threaded)")

	def _on_connect(self, ws, response):
		logger.info("✅ WebSocket Connected. Syncing subscriptions...")

		INDEX_TOKENS = [
			256265,   # NIFTY
			260105,   # BANKNIFTY
			264969    # INDIA VIX
		]

		logger.info("Subscribing index tokens...")
		self.subscribe(INDEX_TOKENS)

		if self.subscriptions:
			self.subscribe(list(self.subscriptions))

	def _on_close(self, ws, code, reason):
		logger.warning(f"⚠️ WebSocket closed: {code} - {reason}")

	def _on_error(self, ws, code, reason):
		logger.error(f"❌ WebSocket error: {code} - {reason}")

	def stop(self):
		logger.info("Stopping WebSocket Manager...")
		self.running = False
		if self.ticker:
			self.ticker.close()

	def disconnect(self):
		"""Alias for stop() - Required by Layer0 validator"""
		return self.stop()

	def connect(self):
		"""Layer 0 contract: Infrastructure connect (delegates to start)."""
		if not self.running:
			self.start()

	def reconnect(self):
		"""Layer 0 contract: Stop and restart the WebSocket connection."""
		logger.info("Reconnecting WebSocket Manager...")
		self.stop()
		self.reconnect_count += 1
		logger.info("🔁 WebSocket reconnect attempt", extra={"reconnect_count": self.reconnect_count})
		self.start()

	def health_check(self) -> dict:
		"""
		Runtime websocket health.
		Used by:
		- Layer 0
		- Layer 1 Step 11
		"""
		connected = bool(
			self.ticker
			and hasattr(self.ticker, "is_connected")
			and self.ticker.is_connected()
		)

		last_tick_seconds = (
			time.time() - self.last_tick_time
			if self.last_tick_time
			else 999
		)

		if connected and last_tick_seconds < 10:
			status = "HEALTHY"
		elif connected and last_tick_seconds < 60:
			status = "DEGRADED"
		else:
			status = "FAIL"

		return {
			"service": "ZERODHA_WEBSOCKET_MANAGER",
			"connection": "CONNECTED" if connected else "DISCONNECTED",
			"status": status,
			"last_tick_seconds": round(last_tick_seconds, 2),
			"subscriptions": len(self.subscriptions),
			"reconnects": self.reconnect_count,
			"ticks_received": self.ticks_received,
			"running": self.running,
		}

	def subscribe(self, tokens: list):
		if not tokens:
			return

		valid_tokens = [t for t in tokens if isinstance(t, int)]
		if not valid_tokens:
			return

		self.subscriptions.update(valid_tokens)
		if self.ticker and self.ticker.is_connected():
			self.ticker.subscribe(valid_tokens)
			self.ticker.set_mode(self.ticker.MODE_FULL, valid_tokens)
			logger.info(
				"📡 Subscribed to tokens",
				extra={"subscribed_count": len(valid_tokens), "total_active": len(self.subscriptions)}
			)
		else:
			logger.info(
				"⌛ Buffered subscription (waiting for connect)",
				extra={"buffered_count": len(valid_tokens)}
			)

	def unsubscribe(self, tokens: list):
		if not tokens:
			return

		valid_tokens = [t for t in tokens if t in self.subscriptions]
		logger.info(f"🔕 Attempting to unsubscribe from {len(valid_tokens)} tokens.")
		if not valid_tokens:
			return

		for t in valid_tokens:
			self.subscriptions.discard(t)

		if self.ticker and self.ticker.is_connected():
			self.ticker.unsubscribe(list(valid_tokens))
			logger.info("🔕 Unsubscribed from tokens", extra={"tokens": list(valid_tokens)})

	def _on_ticks(self, ws, ticks):
		"""
		Layer 1: Broker Tick -> TickNormalizer -> update_live_quote() -> LIVE_QUOTES
		"""
		now = time.time()
		self.last_tick_time = now
		self.ticks_received += len(ticks)

		for tick_data in ticks:
			raw_token = tick_data.get("instrument_token")
			if raw_token is None:
				continue

			token = int(raw_token)
			symbol = TOKEN_SYMBOL_MAP.get(token, str(token))

			# Look up previous canonical tick for delta calculations
			previous = LIVE_QUOTES.get(symbol) or LIVE_QUOTES.get(token)

			# Layer 1: Broker tick -> normalized canonical schema
			normalized = TickNormalizer.normalize(
				tick_data,
				previous=previous,
				received_timestamp=now,
			)

			# Attach raw tick for audit/replay
			normalized["_raw"] = tick_data

			# Layer 1: Single-ownership update (validates + stores)
			update_live_quote(symbol, normalized, token=token)

			# Layer 1: EventBus TICK_UPDATE_EVENT publication
			try:
				from backend.event_bus import event_bus
				loop = getattr(event_bus, "_loop", None)
				if loop is None or loop.is_closed() or not loop.is_running():
					continue

				asyncio.run_coroutine_threadsafe(
					event_bus.publish(
						"TICK_UPDATE_EVENT",
						symbol=symbol,
						ltp=normalized.get("ltp"),
						volume=normalized.get("volume"),
						oi=normalized.get("oi"),
						timestamp=normalized.get("timestamp"),
					),
					loop,
				)
			except Exception:
				pass

		logger.debug("LIVE_QUOTES UPDATED = %d", len(LIVE_QUOTES))

		if len(LIVE_QUOTES) > 0 and len(LIVE_QUOTES) % 100 == 0:
			logger.debug("LIVE_QUOTES Cache Size: %d tokens", len(LIVE_QUOTES))

# Global runtime singleton
websocket_manager = WebsocketManager()
```

---

## 2) Legacy subscription manager
File: backend/data/subscription_manager.py

```python
import asyncio
import logging
from backend.core.market_state import LIVE_QUOTES
from backend.data.option_chain_service import OptionChainService

logger = logging.getLogger(__name__)

class DynamicSubscriptionManager:
	"""
	Monitors index spot prices and manages WebSocket subscriptions 
	to ensure we always follow the ATM strike window.
	"""
	def __init__(self, ws_manager):
		self.ws_manager = ws_manager
		self.managed_tokens = set() # Tokens dynamically managed (options)
		self.last_atm_strikes = {"NIFTY": 0, "BANKNIFTY": 0}
		self.indices = {
			"NIFTY": 256265,
			"BANKNIFTY": 260105
		}

	async def monitor_and_update(self):
		logger.info("📡 Starting Dynamic Subscription Manager...")
		# Initial delay to allow WebSocket to connect and receive first spot ticks
		await asyncio.sleep(5)
        
		while True:
			try:
				await self._update_subscriptions()
			except Exception as e:
				logger.error(f"❌ Error in dynamic subscription update: {e}")
            
			# Check every 30 seconds
			await asyncio.sleep(30)

	async def _update_subscriptions(self):
		required_tokens = set()
        
		for symbol, spot_token in self.indices.items():
			spot = LIVE_QUOTES.get(spot_token, {}).get("ltp")
			if not spot or spot == 0:
				continue
            
			expiries = OptionChainService.get_available_expiries(symbol)

			for expiry in expiries[:8]:
				chain_base = OptionChainService._get_chain_base(
					symbol,
					expiry
				)
				expiry_strikes = chain_base.get("data", [])

				if not expiry_strikes:
					continue
            
				# Find current ATM index for THIS specific expiry block
				atm_idx = min(range(len(expiry_strikes)), key=lambda i: abs(expiry_strikes[i]["strike"] - spot))
				atm_strike = expiry_strikes[atm_idx]["strike"]
                
				# Log ATM shifts using the first (nearest) expiry as a reference
				if expiry == expiries[0] and atm_strike != self.last_atm_strikes[symbol]:
					logger.info(f"🎯 {symbol} ATM Shift: {self.last_atm_strikes[symbol]} -> {atm_strike}")
					self.last_atm_strikes[symbol] = atm_strike
                
				# Define window for THIS expiry: ATM +/- 30 strikes (61 total) to provide a larger scroll buffer
				start = max(0, atm_idx - 30)
				end = min(len(expiry_strikes), atm_idx + 31)
                
				for s in expiry_strikes[start:end]:
					if s["ce_token"]: required_tokens.add(int(s["ce_token"]))
					if s["pe_token"]: required_tokens.add(int(s["pe_token"]))

		# Calculate deltas
		to_subscribe = required_tokens - self.ws_manager.subscriptions
		to_unsubscribe = self.managed_tokens - required_tokens
        
		if to_subscribe:
			self.ws_manager.subscribe(list(to_subscribe))
			self.managed_tokens.update(to_subscribe)
            
		if to_unsubscribe:
			# Only unsubscribe tokens managed by this class
			self.ws_manager.unsubscribe(list(to_unsubscribe))
			self.managed_tokens -= to_unsubscribe
```

---

## 3) Legacy option_chain_manager / service
File: backend/data/option_chain_service.py

```python
import pandas as pd
import os
import time
from datetime import datetime
from backend.broker.zerodha.kite_client import KiteClient
from backend.core.market_state import LIVE_QUOTES
from backend.data.instrument_service import InstrumentService
from backend.analytics.option_chain_analytics import (
	classify_strike_liquidity,
	classify_oi_buildup,
	extract_market_depth,
	compute_strike_distance,
	validate_chain_quality,
	identify_gamma_zones,
)
from backend.analytics.pcr_engine import compute_pcr_snapshot
from backend.analytics.max_pain_engine import calculate_max_pain_hybrid
from backend.analytics.oi_build_up_engine import calculate_oi_build_up_bias
import logging

logger = logging.getLogger(__name__)

class OptionChainService:

	_chain_cache = {}
	_last_nifty_chain = None
	_last_banknifty_chain = None

	@staticmethod
	def _get_chain_base(symbol: str, expiry: str | None = None):
		"""
		Helper to load the basic chain structure for a given underlying.
		"""
		cache_key = f"{symbol}-{expiry or 'nearest'}"
		if cache_key in OptionChainService._chain_cache:
			return OptionChainService._chain_cache[cache_key]
		# Use absolute path to ensure data is found regardless of execution directory
		try:
			df = InstrumentService.load_instruments()
		except Exception as e:
			logger.error(f"❌ Failed to load instruments: {e}")
			return {"expiry": None, "data": []}

		# Filter for the symbol and correct segment
		subset = df[
			(df["name"] == symbol) & 
			(df["segment"] == "NFO-OPT")
		]

		if subset.empty:
			return {"expiry": None, "data": []}

		# Identify the nearest expiry
		expiries = subset["expiry"].dropna().unique()
		if len(expiries) == 0:
			return {"expiry": None, "data": []}

		selected_expiry = expiry
		if selected_expiry is None:
			# Convert expiry strings to datetime objects and find the nearest one
			now = datetime.now().date()
			# Filter for expiries today or in the future, then find the closest
			future_expiries = [pd.to_datetime(e).date() for e in expiries if pd.to_datetime(e).date() >= now]
			if not future_expiries:  # If no future expiries, pick the latest available
				nearest_expiry = max(expiries)
			else:
				nearest_expiry = min(future_expiries).strftime("%Y-%m-%d")
		else:
			# Strictly respect provided expiry
			nearest_expiry = selected_expiry

		# Filter for the chosen expiry before building strikes
		subset = subset[subset["expiry"] == nearest_expiry]


		strikes = {}
		for _, row in subset.iterrows():
			strike = row["strike"]
			if strike not in strikes:
				strikes[strike] = {
					"strike": strike,
					"expiry": nearest_expiry,
					"ce_token": None,
					"pe_token": None,
					"ce_symbol": None,
					"pe_symbol": None
				}

			if row["instrument_type"] == "CE":
				strikes[strike]["ce_token"] = row["instrument_token"]
				strikes[strike]["ce_symbol"] = row["tradingsymbol"]

			elif row["instrument_type"] == "PE":
				strikes[strike]["pe_token"] = row["instrument_token"]
				strikes[strike]["pe_symbol"] = row["tradingsymbol"]

		# Ensure strikes are always returned in ascending order so that
		# subscription windows match display windows.
		sorted_data = sorted(strikes.values(), key=lambda x: x["strike"]) 

		result = {
			"expiry": nearest_expiry,
			"data": sorted_data
		}
		OptionChainService._chain_cache[cache_key] = result
		return result

	@staticmethod
	def get_available_expiries(symbol: str) -> list[str]:
		try:
			df = InstrumentService.load_instruments()
		except Exception as e:
			logger.error(f"❌ Failed to load instruments for expiries: {e}")
			return []

		subset = df[(df["name"] == symbol) & (df["segment"] == "NFO-OPT")]
		expiries = subset["expiry"].dropna().unique().tolist()

		# Only keep expiries from today onwards and cap to first 8
		today = datetime.now().date()
		expiries = sorted(
			e for e in expiries
			if pd.to_datetime(e).date() >= today
		)[:8]
		return expiries


	@staticmethod
	def get_nifty_chain(expiry: str | None = None):
		return OptionChainService._get_chain_base("NIFTY", expiry)

	@staticmethod
	def get_banknifty_chain(expiry: str | None = None):
		return OptionChainService._get_chain_base("BANKNIFTY", expiry)


	@staticmethod
	def get_nifty_option_chain(expiry: str | None = None):
		return OptionChainService._build_live_option_chain("NIFTY", 256265, 50, expiry=expiry)


	@staticmethod
	def get_banknifty_option_chain(expiry: str | None = None):
		return OptionChainService._build_live_option_chain("BANKNIFTY", 260105, 100, expiry=expiry)

	@staticmethod
	def _build_live_option_chain(symbol: str, spot_token: int, atm_step: int, expiry: str | None = None):
		"""
		PURE WEBSOCKET-BASED OPTION CHAIN BUILDER
		Uses LIVE_QUOTES ONLY (no external inputs)
		Layer 3 enriched: liquidity, OI state, depth, distance, max pain, gamma zones.

		NOTE (fallback contract): If this function returns a structure with
		empty `chain` or `spot==0`, it explicitly indicates that live quote
		data for the underlying is unavailable. Callers MUST treat this as a
		"no-live-data" response (not an error) and rely on cached/last-known
		state when available. This behaviour is intentional to avoid crashes
		when market data is temporarily missing.
		"""
		symbol_key = symbol.lower()
		chain_info = OptionChainService._get_chain_base(symbol, expiry=expiry)
		all_strikes = chain_info["data"]
        
		if not all_strikes:
			logger.warning(f"⚠️ {symbol} option chain data is empty. Ensure instruments.csv exists at {InstrumentService.INSTRUMENT_FILE}")
			if symbol == "NIFTY" and OptionChainService._last_nifty_chain:
				return OptionChainService._last_nifty_chain
			if symbol == "BANKNIFTY" and OptionChainService._last_banknifty_chain:
				return OptionChainService._last_banknifty_chain
			return {"spot": 0, "atm": 0, "expiry": None, "chain": []} # Fallback if no base chain and no last known

		# Extract Spot from global LIVE_QUOTES
		spot = LIVE_QUOTES.get(int(spot_token), {}).get("ltp")

		# If live spot is missing or zero, return the last known good chain
		if spot is None or spot == 0:
			logger.warning(f"⚠️ Live spot for {symbol} is 0 or unavailable.")
			if symbol == "NIFTY" and OptionChainService._last_nifty_chain:
				return OptionChainService._last_nifty_chain
			if symbol == "BANKNIFTY" and OptionChainService._last_banknifty_chain:
				return OptionChainService._last_banknifty_chain
			return {"spot": 0, "atm": 0, "expiry": None, "chain": []} # Fallback if no live spot and no last known

		atm_idx = min(range(len(all_strikes)), key=lambda i: abs(all_strikes[i]["strike"] - spot))
		atm_strike = all_strikes[atm_idx]["strike"]

		# Increased window to +/- 30 strikes (61 total) to provide a more stable scrollable area
		start = max(0, atm_idx - 30)
		end = min(len(all_strikes), atm_idx + 31)
		selected = all_strikes[start:end]

		data = []
		for s in selected:
			ce_token = int(s['ce_token']) if s.get('ce_token') else None
			pe_token = int(s['pe_token']) if s.get('pe_token') else None

			# Ensure ce_q and pe_q are always dictionaries, defaulting to empty if token is None or not in LIVE_QUOTES
			ce_q = LIVE_QUOTES.get(ce_token, {}) if ce_token is not None else {}
			pe_q = LIVE_QUOTES.get(pe_token, {}) if pe_token is not None else {}

			ce_ltp    = ce_q.get("ltp", 0) or 0
			pe_ltp    = pe_q.get("ltp", 0) or 0
			ce_oi     = ce_q.get("oi", 0) or 0
			pe_oi     = pe_q.get("oi", 0) or 0
			ce_vol    = ce_q.get("volume", 0) or 0
			pe_vol    = pe_q.get("volume", 0) or 0
			ce_delta  = ce_q.get("change_oi", 0) or 0
			pe_delta  = pe_q.get("change_oi", 0) or 0
			ce_prev   = ce_q.get("previous_price", 0) or 0
			pe_prev   = pe_q.get("previous_price", 0) or 0

			# Layer 3 per-strike analytics
			liquidity = classify_strike_liquidity(
				ce_q, pe_q, ce_ltp, pe_ltp, ce_vol, pe_vol, ce_oi, pe_oi
			)
			oi_state = classify_oi_buildup(ce_ltp, ce_prev, ce_delta, pe_ltp, pe_prev, pe_delta)
			ce_depth = extract_market_depth(ce_q)
			pe_depth = extract_market_depth(pe_q)
			distance = compute_strike_distance(s["strike"], spot, atm_step)

			data.append({
				"strike": s["strike"],
				"ce_token": s["ce_token"],
				"pe_token": s["pe_token"],
				"expiry_date": s["expiry"],
				"ce_ltp": ce_ltp,
				"ce_prev_ltp": ce_prev,
				"ce_price_chg": ce_q.get("price_change", 0) or 0,
				"ce_oi": ce_oi,
				"ce_volume": ce_vol,
				"ce_change_oi": ce_delta,
				"ce_delta_oi": ce_delta,
				"ce_spread": ce_q.get("spread", 0) or 0,
				"pe_ltp": pe_ltp,
				"pe_prev_ltp": pe_prev,
				"pe_price_chg": pe_q.get("price_change", 0) or 0,
				"pe_oi": pe_oi,
				"pe_volume": pe_vol,
				"pe_change_oi": pe_delta,
				"pe_delta_oi": pe_delta,
				"pe_spread": pe_q.get("spread", 0) or 0,
				# Layer 3 enrichment
				"liquidity": liquidity,
				"oi_state_ce": oi_state["ce_state"],
				"oi_state_pe": oi_state["pe_state"],
				"ce_depth": ce_depth,
				"pe_depth": pe_depth,
				"strike_distance": distance["distance"],
				"distance_pct": distance["distance_pct"],
				"moneyness": distance["moneyness"],
			})

		# Analytical overlays
		pcr_snap = compute_pcr_snapshot(data, spot)
		max_pain, _ = calculate_max_pain_hybrid(data, spot, window_size=5)
		oi_bias = calculate_oi_build_up_bias(data, spot)
		gamma_zones = identify_gamma_zones(data, spot, top_n=3)

		result = {
			"spot": spot,
			"atm": atm_strike,
			"expiry": chain_info["expiry"],
			"chain": data,
			"pcr": pcr_snap["pcr"],
			"pcr_sentiment": pcr_snap["sentiment"],
			"max_pain": max_pain,
			"flow_bias": oi_bias,
			"gamma_zones": gamma_zones,
			"strike_interval": atm_step,
			"n_strikes": len(data),
		}

		# Chain quality validation
		result["chain_quality"] = validate_chain_quality(result)

		if symbol == "NIFTY":
			OptionChainService._last_nifty_chain = result
		elif symbol == "BANKNIFTY":
			OptionChainService._last_banknifty_chain = result
            
		return result
```

---

## 4) Legacy market_state
File: backend/core/market_state.py

```python
import time
import os
import logging
import threading
from collections import deque
from typing import Any, Dict, Optional, Tuple

logger = logging.getLogger(__name__)

# Central shared state (NO IMPORTS = SAFE)
LIVE_QUOTES = {}
# Lock to protect concurrent access to LIVE_QUOTES, TOKEN_SYMBOL_MAP and GLOBAL_STATE
MARKET_STATE_LOCK = threading.RLock()

logger.debug(
	"[MARKET_STATE IMPORT] pid=%s id=%s",
	os.getpid(),
	id(LIVE_QUOTES),
)

TOKEN_SYMBOL_MAP = {}

# Layer 2 — Global Market State (Volatility Context)
GLOBAL_STATE = {"vix": 15.0}

# ---------------------------------------------------------------------------
# Layer 1 — Tick Validation
# ---------------------------------------------------------------------------

_INVALID_TICK_LOG_RATE = 0  # throttle repeated log spam


def validate_tick(payload: dict) -> Tuple[bool, Optional[str]]:
	"""Validate a normalized tick dict before it enters LIVE_QUOTES.

	Returns (is_valid, reason).
	"""
	if not isinstance(payload, dict):
		return False, "payload is not a dict"

	ltp = payload.get("ltp")
	if ltp is None:
		return False, "ltp is missing"
	try:
		ltp_val = float(ltp)
	except (TypeError, ValueError):
		return False, f"ltp is not numeric: {ltp!r}"
	if ltp_val <= 0:
		return False, f"ltp is non-positive: {ltp_val}"

	ts = payload.get("timestamp") or payload.get("event_timestamp") or payload.get("received_timestamp")
	if ts is None:
		return False, "timestamp is missing"

	# volume — allow 0 (e.g. index spot) but reject non-numeric
	vol = payload.get("volume", 0)
	if vol is not None:
		try:
			float(vol)
		except (TypeError, ValueError):
			return False, f"volume is not numeric: {vol!r}"

	# oi — allow 0 but reject non-numeric
	oi = payload.get("oi", 0)
	if oi is not None:
		try:
			float(oi)
		except (TypeError, ValueError):
			return False, f"oi is not numeric: {oi!r}"

	# depth structure (optional but must be dict if present)
	depth = payload.get("depth") or payload.get("market_depth")
	if depth is not None and not isinstance(depth, dict):
		return False, f"depth is not a dict: {type(depth).__name__}"

	return True, None


# ---------------------------------------------------------------------------
# Layer 1 — Latency Monitoring
# ---------------------------------------------------------------------------

_LATENCY_BUFFER: deque = deque(maxlen=1000)  # ring buffer of latency samples


def record_latency(event_timestamp: Any, received_timestamp: Any) -> None:
	"""Record broker latency and processing latency for a tick."""
	try:
		now = time.time()
		evt = float(event_timestamp) if event_timestamp else None
		rcv = float(received_timestamp) if received_timestamp else None

		broker_latency = (rcv - evt) if (evt and rcv) else None
		processing_latency = (now - rcv) if rcv else None

		if broker_latency is not None or processing_latency is not None:
			_LATENCY_BUFFER.append({
				"broker_latency": broker_latency,
				"processing_latency": processing_latency,
				"ts": now,
			})
	except Exception:
		pass


def get_latency_stats() -> Dict[str, Any]:
	"""Return avg/p95/max latency stats from the ring buffer."""
	if not _LATENCY_BUFFER:
		return {"sample_count": 0, "broker_latency": {}, "processing_latency": {}}

	samples = list(_LATENCY_BUFFER)
	broker_lats = sorted([s["broker_latency"] for s in samples if s["broker_latency"] is not None])
	proc_lats = sorted([s["processing_latency"] for s in samples if s["processing_latency"] is not None])

	def _stats(vals):
		if not vals:
			return {}
		n = len(vals)
		p95_idx = min(int(n * 0.95), n - 1)
		return {
			"avg": round(sum(vals) / n, 4),
			"p95": round(vals[p95_idx], 4),
			"max": round(vals[-1], 4),
			"min": round(vals[0], 4),
			"count": n,
		}

	return {
		"sample_count": len(samples),
		"broker_latency": _stats(broker_lats),
		"processing_latency": _stats(proc_lats),
	}


# ---------------------------------------------------------------------------
# Layer 1 — LIVE_QUOTES Update Contract
# ---------------------------------------------------------------------------

def update_live_quote(symbol: str, payload: dict, token: int | None = None):
	"""Single-ownership LIVE_QUOTES updater.

	All Layer-1 writers must use this function instead of mutating LIVE_QUOTES
	directly.
	"""

	if symbol is None:
		raise ValueError("symbol is required")

	if not isinstance(payload, dict):
		raise ValueError("payload must be a dict")

	# Layer 1: Tick Validation
	is_valid, reason = validate_tick(payload)
	if not is_valid:
		logger.warning(f"REJECTED invalid tick for {symbol}: {reason}")
		return None

	# Record latency for monitoring
	record_latency(
		payload.get("event_timestamp") or payload.get("timestamp"),
		payload.get("received_timestamp"),
	)

	# Canonical schema (enforce presence of required keys)
	canonical = {
		"ltp": payload.get("ltp"),
		"volume": payload.get("volume"),
		"oi": payload.get("oi"),
		"change_oi": payload.get("change_oi"),
		"market_depth": payload.get("market_depth") or payload.get("depth") or {},
		"bid_ask_spread": payload.get("bid_ask_spread") or {},
		"timestamp": payload.get("timestamp") or payload.get("event_timestamp") or payload.get("received_timestamp") or time.time(),
		# required for latency/staleness
		"event_timestamp": payload.get("event_timestamp") or payload.get("timestamp") or payload.get("received_timestamp"),
		"received_timestamp": payload.get("received_timestamp") or time.time(),
		# extra analytics fields (keep if provided)
		"spot_ltp": payload.get("spot_ltp"),
		"previous_price": payload.get("previous_price"),
		"price_change": payload.get("price_change"),
		"volume_change": payload.get("volume_change"),
		"volume_acceleration": payload.get("volume_acceleration"),
		"spread": payload.get("spread"),
		"spread_pct": payload.get("spread_pct"),
		"depth": payload.get("depth") or (payload.get("market_depth") or {}),
		"_raw": payload.get("_raw"),
	}

	with MARKET_STATE_LOCK:
		LIVE_QUOTES[symbol] = canonical
		# Also allow token-based alias storage if token provided
		if token is not None:
			LIVE_QUOTES[token] = canonical

		logger.debug(
			"[UPDATE] pid=%s id=%s len=%d symbol=%s",
			os.getpid(),
			id(LIVE_QUOTES),
			len(LIVE_QUOTES),
			symbol,
		)

	return canonical


def cleanup_stale_quotes(threshold_seconds: int = 60):
	"""Removes quotes from LIVE_QUOTES that have not been updated within the threshold."""
	now = time.time()
	with MARKET_STATE_LOCK:
		stale_tokens = [
			token for token, quote in list(LIVE_QUOTES.items())
			if now - quote.get("timestamp", quote.get("ts", now)) > threshold_seconds
		]
		for token in stale_tokens:
			try:
				del LIVE_QUOTES[token]
			except KeyError:
				pass

def dump_quotes():
	"""Prints a debug snapshot of the current LIVE_QUOTES cache."""
	logger.debug("\n========== LIVE QUOTES ==========")
	logger.debug("COUNT = %d", len(LIVE_QUOTES))

	sample = list(LIVE_QUOTES.items())[:10]
	for token, data in sample:
		logger.debug("%s %s", token, data)
```

---

Notes:
- These are legacy modules kept for reference and debugging. They mirror the older `backend` package implementations and are read-only copies.
