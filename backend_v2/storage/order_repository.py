"""Persistent repository for submitted broker orders.

Prevents loss of broker response data (exchange_order_id, status,
filled_quantity, broker_response, etc.) across restarts.

Thread-safe, backed by a JSON file on disk.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Any


class OrderRepository:
    """Repository for order records.

    Each record stores at minimum:

      ``order_id``           — internal order identifier
      ``exchange_order_id``  — broker-assigned exchange order ID
      ``symbol``             — traded instrument
      ``status``             — current order status string
      ``filled_quantity``    — quantity filled so far
      ``pending_quantity``   — quantity still pending
      ``average_price``      — average fill price
      ``exchange``           — exchange (NSE, BSE, NFO, …)
      ``created_at``         — ISO UTC timestamp of creation
      ``updated_at``         — ISO UTC timestamp of last update
      ``broker_response``    — full broker API response dict
      ``broker``             — broker name (e.g. "zerodha")
      ``transaction_type``   — BUY / SELL
      ``product``            — MIS, CNC, NRML, …
      ``order_type``         — MARKET, LIMIT, SL, SLM, …
      ``variety``            — regular, amo, co, iceberg, auction
      ``trigger_price``      — optional SL trigger price
      ``tag``                — optional client tag
      ``rejection_reason``   — populated when status == REJECTED
    """

    def __init__(self, storage_path: str | None = None) -> None:
        self._lock = RLock()
        self._storage_path = Path(
            storage_path or "backend_v2/storage/orders.json"
        )
        self._storage_path.parent.mkdir(parents=True, exist_ok=True)
        self._orders: dict[str, dict[str, Any]] = {}
        self._load()

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def _load(self) -> None:
        """Load orders from disk into memory."""
        if not self._storage_path.exists():
            return
        try:
            with self._storage_path.open("r", encoding="utf-8") as fh:
                payload = json.load(fh)
        except (json.JSONDecodeError, OSError):
            return
        items = payload if isinstance(payload, list) else []
        for item in items:
            if isinstance(item, dict) and item.get("order_id"):
                self._orders[item["order_id"]] = item

    def _persist(self) -> None:
        """Write all in-memory orders to disk."""
        with self._storage_path.open("w", encoding="utf-8") as fh:
            json.dump(
                list(self._orders.values()),
                fh,
                indent=2,
                sort_keys=True,
                default=str,
            )

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------

    def save(self, record: dict[str, Any]) -> dict[str, Any]:
        """Insert a new order record.

        If *record* contains no ``order_id`` one is auto-generated.
        ``created_at`` and ``updated_at`` are set to the current UTC time.
        """
        with self._lock:
            now = datetime.now(timezone.utc).isoformat()
            order_id = record.get("order_id") or _generate_order_id(record)
            entry = {
                "order_id": order_id,
                "exchange_order_id": record.get("exchange_order_id"),
                "symbol": record.get("symbol"),
                "status": record.get("status", "PENDING"),
                "filled_quantity": record.get("filled_quantity", 0),
                "pending_quantity": record.get("pending_quantity", 0),
                "average_price": record.get("average_price"),
                "exchange": record.get("exchange"),
                "broker": record.get("broker", "zerodha"),
                "transaction_type": record.get("transaction_type"),
                "product": record.get("product"),
                "order_type": record.get("order_type"),
                "variety": record.get("variety", "regular"),
                "trigger_price": record.get("trigger_price"),
                "quantity": record.get("quantity", 0),
                "tag": record.get("tag"),
                "rejection_reason": record.get("rejection_reason"),
                "broker_response": record.get("broker_response"),
                "created_at": now,
                "updated_at": now,
            }
            self._orders[order_id] = entry
            self._persist()
            return dict(entry)

    def update(self, order_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        """Update an existing order record.

        Only the keys present in *updates* are changed. ``updated_at`` is
        refreshed automatically. Returns the updated record or ``None`` if
        *order_id* was not found.
        """
        with self._lock:
            record = self._orders.get(order_id)
            if record is None:
                return None
            now = datetime.now(timezone.utc).isoformat()
            for key, value in updates.items():
                if key in ("order_id", "created_at"):
                    continue  # immutable fields
                if key == "broker_response" and value is not None:
                    # Merge broker_response so existing fields are not lost
                    existing = record.get("broker_response") or {}
                    if isinstance(existing, dict) and isinstance(value, dict):
                        merged = dict(existing)
                        merged.update(value)
                        record["broker_response"] = merged
                        continue
                record[key] = value
            record["updated_at"] = now
            self._orders[order_id] = record
            self._persist()
            return dict(record)

    def find(self, order_id: str) -> dict[str, Any] | None:
        """Look up a single order by its *order_id*."""
        with self._lock:
            record = self._orders.get(order_id)
            return dict(record) if record is not None else None

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------

    def list_open(self) -> list[dict[str, Any]]:
        """Return all orders that are still live.

        Live statuses: PENDING, SUBMITTED, TRIGGER_PENDING, OPEN, PARTIALLY_FILLED.
        """
        live_statuses = {
            "PENDING",
            "SUBMITTED",
            "TRIGGER_PENDING",
            "OPEN",
            "PARTIALLY_FILLED",
        }
        with self._lock:
            return [
                dict(r)
                for r in self._orders.values()
                if r.get("status") in live_statuses
            ]

    def list_today(self) -> list[dict[str, Any]]:
        """Return all orders created today (UTC)."""
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        with self._lock:
            return [
                dict(r)
                for r in self._orders.values()
                if isinstance(r.get("created_at"), str)
                and r["created_at"].startswith(today)
            ]

    def list_by_symbol(self, symbol: str) -> list[dict[str, Any]]:
        """Return all orders for a given symbol."""
        with self._lock:
            return [
                dict(r) for r in self._orders.values() if r.get("symbol") == symbol
            ]

    def list_all(self) -> list[dict[str, Any]]:
        """Return every stored order."""
        with self._lock:
            return [dict(r) for r in self._orders.values()]

    def count(self) -> int:
        """Return total number of stored orders."""
        with self._lock:
            return len(self._orders)


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------

_order_counter = 0


def _generate_order_id(record: dict[str, Any]) -> str:
    """Create a unique order ID from available data."""
    global _order_counter
    _order_counter += 1
    symbol = record.get("symbol", "UNKNOWN")
    ts = datetime.now(timezone.utc).strftime("%H%M%S%f")
    return f"ORD-{symbol}-{ts}-{_order_counter}"
