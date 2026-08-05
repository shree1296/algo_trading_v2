from __future__ import annotations

from threading import RLock
from typing import Any


class OutcomeRepository:
    """Repository for outcome-related persistence in backend_v2."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._outcomes: list[dict[str, Any]] = []
        self._dataset: list[dict[str, Any]] = []
        self._history: list[dict[str, Any]] = []

    def save(self, namespace: str, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            if namespace == "OUTCOMES":
                self._outcomes.append(payload)
            elif namespace == "DATASET":
                self._dataset.append(payload)
            else:
                self._history.append(payload)
            return payload

    def list(self, namespace: str) -> list[dict[str, Any]]:
        with self._lock:
            if namespace == "OUTCOMES":
                return list(self._outcomes)
            if namespace == "DATASET":
                return list(self._dataset)
            return list(self._history)

    def get_latest(self, namespace: str) -> dict[str, Any] | None:
        with self._lock:
            if namespace == "OUTCOMES":
                return self._outcomes[-1] if self._outcomes else None
            if namespace == "DATASET":
                return self._dataset[-1] if self._dataset else None
            return self._history[-1] if self._history else None

    def save_outcome(self, outcome: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            print("=" * 80)
            print("Repository Save")
            print(outcome)
            print("=" * 80)

            self._outcomes.append(outcome)

            print("Repository Count =", len(self._outcomes))

            return outcome

    def save_dataset_row(self, row: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            self._dataset.append(row)
            return row

    def save_prediction_history(self, record: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            self._history.append(record)
            return record

    def list_outcomes(self) -> list[dict[str, Any]]:
        with self._lock:
            print("=" * 80)
            print("Repository Returning Outcomes")

            outcomes = list(self._outcomes)
            for x in outcomes[-5:]:
                print(x)

            print("=" * 80)
            return outcomes

    def list_dataset(self) -> list[dict[str, Any]]:
        with self._lock:
            return list(self._dataset)

    def list_history(self) -> list[dict[str, Any]]:
        with self._lock:
            return list(self._history)
