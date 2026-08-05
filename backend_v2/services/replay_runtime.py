from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from backend_v2.core.event_bus import event_bus
from backend_v2.core.logger import get_logger

logger = get_logger(__name__)


class ReplayClock:
    """Simple deterministic clock for replayed historical runs."""

    def __init__(self) -> None:
        self._current_timestamp: datetime | None = None
        self._start_timestamp: datetime | None = None
        self._status = "idle"
        self._speed = 1.0

    def start(self, start_timestamp: datetime | None = None) -> None:
        self._start_timestamp = start_timestamp or datetime.utcnow()
        self._current_timestamp = self._start_timestamp
        self._status = "running"

    def pause(self) -> None:
        self._status = "paused"

    def stop(self) -> None:
        self._status = "stopped"

    def advance(self, seconds: float = 1.0) -> datetime:
        if self._current_timestamp is None:
            self.start()
        self._current_timestamp = self._current_timestamp + timedelta(seconds=seconds * self._speed)
        return self._current_timestamp

    def current_timestamp(self) -> datetime | None:
        return self._current_timestamp

    def get_state(self) -> dict[str, Any]:
        return {
            "status": self._status,
            "current_timestamp": self._current_timestamp.isoformat() if self._current_timestamp else None,
            "speed": self._speed,
        }


class DatasetRegistry:
    """Minimal dataset registry that resolves versioned historical payloads."""

    def __init__(self) -> None:
        self._datasets: dict[str, dict[str, list[dict[str, Any]]]] = {}

    def register_dataset(self, dataset_id: str, version: str, rows: list[dict[str, Any]]) -> None:
        self._datasets.setdefault(dataset_id, {})[version] = rows

    def resolve_dataset(self, dataset_id: str, version: str | None = None) -> dict[str, Any]:
        versions = self._datasets.get(dataset_id, {})
        if not versions:
            raise KeyError(f"Dataset {dataset_id} not found")
        selected_version = version or sorted(versions.keys())[-1]
        rows = versions[selected_version]
        return {"dataset_id": dataset_id, "version": selected_version, "rows": rows}


class ReplayMarketFeed:
    """Publishes replayed market updates from a dataset registry."""

    def __init__(self, replay_clock: ReplayClock, dataset_registry: DatasetRegistry) -> None:
        self.replay_clock = replay_clock
        self.dataset_registry = dataset_registry
        self._emitted: list[dict[str, Any]] = []

    def publish_dataset(self, dataset_id: str, version: str | None = None) -> list[dict[str, Any]]:
        dataset = self.dataset_registry.resolve_dataset(dataset_id, version=version)
        rows = dataset["rows"]
        for row in rows:
            payload = {
                "event_type": "TICK_UPDATE_EVENT",
                "symbol": dataset_id,
                "timestamp": row.get("timestamp"),
                "price": row.get("price"),
                "volume": row.get("volume"),
            }
            self._emitted.append(payload)
            event_bus.publish_sync("TICK_UPDATE_EVENT", payload)
        return self._emitted


class HistoricalReplayRuntime:
    """Coordinates replay state and feeds deterministic events into the runtime."""

    def __init__(self, replay_clock: ReplayClock, replay_market_feed: ReplayMarketFeed, dataset_registry: DatasetRegistry) -> None:
        self.replay_clock = replay_clock
        self.replay_market_feed = replay_market_feed
        self.dataset_registry = dataset_registry
        self._status = "idle"
        self._current_run_id: str | None = None
        self._dataset_id: str | None = None
        self._dataset_version: str | None = None
        self._cursor = 0

    def start(self, run_id: str, dataset_id: str, dataset_version: str | None = None) -> dict[str, Any]:
        self._current_run_id = run_id
        self._dataset_id = dataset_id
        self._dataset_version = dataset_version
        self._status = "running"
        self.replay_clock.start(start_timestamp=datetime.fromisoformat("2024-06-03T09:15:00"))
        event_bus.publish_sync("REPLAY_STARTED", {"runId": run_id, "datasetId": dataset_id, "datasetVersion": dataset_version})
        return self.get_state()

    def next_tick(self) -> dict[str, Any]:
        if self._dataset_id is None:
            raise RuntimeError("Replay runtime has not been started")
        dataset = self.dataset_registry.resolve_dataset(self._dataset_id, version=self._dataset_version)
        rows = dataset["rows"]
        if self._cursor >= len(rows):
            self._status = "finished"
            event_bus.publish_sync("REPLAY_FINISHED", {"runId": self._current_run_id})
            return self.get_state()

        row = rows[self._cursor]
        self._cursor += 1
        self.replay_clock.advance(seconds=1.0)
        payload = {
            "event_type": "TICK_UPDATE_EVENT",
            "symbol": self._dataset_id,
            "timestamp": row.get("timestamp"),
            "price": row.get("price"),
            "volume": row.get("volume"),
        }
        event_bus.publish_sync("TICK_UPDATE_EVENT", payload)
        return payload

    def stop(self) -> dict[str, Any]:
        self._status = "stopped"
        return self.get_state()

    def get_state(self) -> dict[str, Any]:
        return {
            "status": self._status,
            "runId": self._current_run_id,
            "datasetId": self._dataset_id,
            "datasetVersion": self._dataset_version,
            "cursor": self._cursor,
            "clock": self.replay_clock.get_state(),
        }
