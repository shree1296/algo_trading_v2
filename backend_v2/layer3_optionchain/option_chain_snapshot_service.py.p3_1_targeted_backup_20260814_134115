"""Persistent snapshot service for option chain data.

Stores the last valid option chain snapshot to disk so that after a
restart or when the market is closed, the dashboard can display the
last available data instead of zeros.

Design (mirrors MarketSnapshotService):
  - Persists whenever valid non-zero chain data is built.
  - Loads from disk as emergency fallback when live data is unavailable.
  - Stores full snapshot including chain, spot, ATM, PCR, max_pain, etc.
  - Never blocks the pipeline on disk I/O errors.
"""

from __future__ import annotations

import json
import logging
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

logger = logging.getLogger(__name__)

# ── Constants ───────────────────────────────────────────────────────

# parents[2] resolves: backend_v2/layer3_optionchain/ → backend_v2/ → project_root
# This is identical to the pattern used by MarketSnapshotService (parents[2]).
_SNAPSHOT_PATH = Path(__file__).resolve().parents[2] / "data" / "option_chain_snapshot.json"


# ── Helper ──────────────────────────────────────────────────────────

def _has_non_zero_ltp(chain: list[dict[str, Any]]) -> bool:
    """Check if any row in the chain has non-zero CE or PE LTP."""
    for row in chain:
        try:
            if float(row.get("ce_ltp", 0) or 0) > 0 or float(row.get("pe_ltp", 0) or 0) > 0:
                return True
        except (TypeError, ValueError):
            pass
    return False


# ── Service ─────────────────────────────────────────────────────────

class OptionChainSnapshotService:
    """Persistent snapshot for option chain data.

    Usage:
        snapshot_service = OptionChainSnapshotService()
        snapshot_service.save(symbol, snapshot)   # On valid data
        snapshot = snapshot_service.load(symbol)  # Fallback
    """

    def __init__(self) -> None:
        self._loaded_data: dict[str, Any] | None = None

    # ── Public API ──────────────────────────────────────────────

    def save(self, symbol: str, snapshot: dict[str, Any]) -> None:
        """Persist the snapshot to disk if it contains valid non-zero data.

        Only saves when the chain has at least one row with non-zero LTP.
        This prevents zeros from overwriting the last good snapshot.
        """
        chain = snapshot.get("chain", [])
        if not _has_non_zero_ltp(chain):
            # Never persist a zero snapshot — would corrupt the fallback
            logger.debug("Snapshot save skipped for %s — no non-zero LTP data", symbol)
            return

        try:
            # Load existing data first to merge (multi-symbol support)
            existing = self._load_raw()

            if existing is None:
                existing = {
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "unix_ts": time.time(),
                    "symbols": {},
                }

            # Update this symbol's snapshot
            existing["symbols"][symbol] = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "unix_ts": time.time(),
                "spot": snapshot.get("spot"),
                "atm": snapshot.get("atm"),
                "expiry": snapshot.get("expiry"),
                "chain": chain,
                "pcr": snapshot.get("pcr"),
                "pcr_sentiment": snapshot.get("pcr_sentiment"),
                "max_pain": snapshot.get("max_pain"),
                "flow_bias": snapshot.get("flow_bias"),
                "gamma_zones": snapshot.get("gamma_zones", []),
                "strike_interval": snapshot.get("strike_interval"),
                "n_strikes": snapshot.get("n_strikes", len(chain)),
                "chain_quality": snapshot.get("chain_quality", {}),
            }
            existing["timestamp"] = datetime.now(timezone.utc).isoformat()
            existing["unix_ts"] = time.time()

            # Write atomically using a unique temporary file name to avoid collisions
            _SNAPSHOT_PATH.parent.mkdir(parents=True, exist_ok=True)
            tmp_path = _SNAPSHOT_PATH.with_name(
                f"{_SNAPSHOT_PATH.stem}.{uuid4().hex}.tmp"
            )
            tmp_path.write_text(
                json.dumps(existing, indent=2, default=str),
                encoding="utf-8",
            )
            # Use os.replace() instead of Path.rename() for atomic replacement on all platforms
            os.replace(tmp_path, _SNAPSHOT_PATH)
            self._loaded_data = existing
            logger.debug("Option chain snapshot saved for %s (%d strikes)", symbol, len(chain))
        except OSError:
            logger.exception("Failed to write option chain snapshot for %s", symbol)

    def load(self, symbol: str) -> dict[str, Any] | None:
        """Load the last persisted snapshot for a specific symbol from disk.

        Returns None if no snapshot exists or if the symbol has no data.
        """
        data = self._load_raw()
        if data is None:
            return None
        return data.get("symbols", {}).get(symbol)

    def load_all(self) -> dict[str, Any] | None:
        """Load the entire persisted snapshot (all symbols)."""
        return self._load_raw()

    # ── Internal ────────────────────────────────────────────────

    def _load_raw(self) -> dict[str, Any] | None:
        """Load raw snapshot data from disk."""
        if self._loaded_data is not None:
            return self._loaded_data

        if not _SNAPSHOT_PATH.exists():
            return None
        try:
            data = json.loads(_SNAPSHOT_PATH.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                return None
            self._loaded_data = data
            return data
        except (json.JSONDecodeError, OSError):
            logger.warning("Failed to load option chain snapshot from %s", _SNAPSHOT_PATH)
            return None

    def clear(self) -> None:
        """Clear the in-memory cache (force re-read from disk on next load)."""
        self._loaded_data = None


# ── Global Singleton ────────────────────────────────────────────────

option_chain_snapshot_service = OptionChainSnapshotService()