"""Periodic snapshot persistence for index quotes.

Stores the latest index quotes to disk so that after a
restart or when the market is closed, the dashboard can display the
last available data.

Design principles:
  - Persists every 120 seconds during market hours (throttled, not per-tick).
  - Forces a save on clean shutdown via the Scheduler.
  - Snapshot is an emergency fallback only — REST refresh is preferred.
  - Never writes LIVE_QUOTES state — only reads the canonical values.
"""

from __future__ import annotations

import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from backend_v2.layer1_market.market_state import LIVE_QUOTES, MARKET_STATE_LOCK, SYMBOL_TO_TOKEN

logger = logging.getLogger(__name__)

# ── Constants ───────────────────────────────────────────────────────

_SNAPSHOT_PATH = Path(__file__).resolve().parents[2] / "data" / "market_snapshot.json"
_SAVE_INTERVAL_SECONDS = 120  # Every 2 minutes


# ── Service ─────────────────────────────────────────────────────────

class MarketSnapshotService:
    """Periodic snapshot persistence for index quotes.

    Usage (via Scheduler):
        snapshot_service = MarketSnapshotService()
        scheduler.register_task("market_snapshot", snapshot_service.save, interval=120)
    """

    def __init__(self) -> None:
        self._last_save_time: float = 0.0
        self._running = False

    # ── Public API ──────────────────────────────────────────────

    def start(self) -> None:
        """Prepare the service (no-op; saves are driven by the scheduler)."""
        self._running = True
        logger.info("MarketSnapshotService ready (save interval=%ss)", _SAVE_INTERVAL_SECONDS)

    def stop(self) -> None:
        """Force a final save on shutdown."""
        if not self._running:
            return
        self._running = False
        self._persist_now()
        logger.info("MarketSnapshotService stopped — final snapshot saved")

    def startup(self) -> None:
        """Lifecycle-compatible startup alias."""
        self.start()

    def disconnect(self) -> None:
        """Lifecycle-compatible disconnect alias."""
        self.stop()

    def save(self) -> None:
        """Scheduled save — throttled to once per _SAVE_INTERVAL_SECONDS."""
        now = time.time()
        if now - self._last_save_time < _SAVE_INTERVAL_SECONDS:
            return
        self._persist_now()

    def load(self) -> dict[str, Any] | None:
        """Load the last persisted snapshot from disk.

        Returns None if no snapshot exists or if it's corrupted.
        """
        if not _SNAPSHOT_PATH.exists():
            return None
        try:
            data = json.loads(_SNAPSHOT_PATH.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                return None
            return data
        except (json.JSONDecodeError, OSError):
            logger.warning("Failed to load market snapshot from %s", _SNAPSHOT_PATH)
            return None

    # ── Internal ────────────────────────────────────────────────

    def _persist_now(self) -> None:
        """Snapshot the current index quotes from LIVE_QUOTES to disk.

        Iterates over all canonical index symbols defined in SYMBOL_TO_TOKEN
        and saves their latest values (ltp, oi, volume, timestamp) if present.
        """
        snapshot: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "unix_ts": time.time(),
            "source": "LIVE",
            "indices": {},
        }

        with MARKET_STATE_LOCK:
            for symbol, token in SYMBOL_TO_TOKEN.items():
                # Try to get quote by symbol, then by token (int), then by token (str)
                quote = (
                    LIVE_QUOTES.get(symbol)
                    or LIVE_QUOTES.get(token)
                    or LIVE_QUOTES.get(str(token))
                )
                if quote and isinstance(quote, dict):
                    ltp = quote.get("ltp") or quote.get("spot") or quote.get("price")
                    if ltp is not None:
                        try:
                            ltp_val = float(ltp)
                            if ltp_val > 0:  # reject zero/negative
                                snapshot["indices"][symbol] = {
                                    "ltp": ltp_val,
                                    "oi": float(quote.get("oi")) if quote.get("oi") is not None else None,
                                    "volume": float(quote.get("volume")) if quote.get("volume") is not None else None,
                                    "timestamp": quote.get("timestamp"),
                                }
                        except (TypeError, ValueError):
                            pass

        if not snapshot["indices"]:
            # Nothing worth persisting
            logger.debug("Market snapshot skipped — no index data in LIVE_QUOTES")
            return

        try:
            _SNAPSHOT_PATH.parent.mkdir(parents=True, exist_ok=True)
            _SNAPSHOT_PATH.write_text(
                json.dumps(snapshot, indent=2, default=str),
                encoding="utf-8",
            )
            self._last_save_time = time.time()
            logger.debug("Market snapshot saved (%d indices)", len(snapshot["indices"]))
        except OSError:
            logger.exception("Failed to write market snapshot to %s", _SNAPSHOT_PATH)


# ── Global Singleton ────────────────────────────────────────────────

market_snapshot_service = MarketSnapshotService()