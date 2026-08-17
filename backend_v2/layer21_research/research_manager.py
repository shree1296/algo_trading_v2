from __future__ import annotations

from threading import RLock
from typing import Any

from backend_v2.core.event_bus import event_bus
from backend_v2.storage.research_repository import ResearchRepository

from .research_engine import ResearchEngine


class ResearchManager:
    """Coordinate research execution and persistence."""

    def __init__(
        self,
        repository: ResearchRepository | None = None,
        engine: ResearchEngine | None = None,
        bus: Any | None = None,
    ) -> None:
        self.repository = repository or ResearchRepository()
        self.engine = engine or ResearchEngine()
        self.bus = bus or event_bus
        self._lock = RLock()

    def evaluate_event(self, event_type: str, payload: dict[str, Any] | None) -> dict[str, Any] | None:
        with self._lock:
            if payload is None or not isinstance(payload, dict):
                return None

            self.repository.save("RESEARCH_INPUT_EVENTS", {"event_type": event_type, "payload": payload})
            research_payload = {"event_type": event_type, "payload": payload}
            result = self.engine.execute_research(research_payload)

            if result.get("valid"):
                experiment = result["result"]
                self.repository.save("RESEARCH_EXPERIMENTS", experiment)
                self.repository.save("TRAINED_MODELS", experiment.get("trained_model", {}))
                self.repository.save("BENCHMARK_RESULTS", experiment.get("benchmark", {}))
                self.repository.save("ARCHITECTURE_RESULTS", experiment.get("architecture_results", {}))
                self.repository.save("HYPERPARAMETER_RESULTS", experiment.get("hyperparameter_results", {}))
                self.repository.save("CANDIDATE_MODELS", experiment.get("candidate_model", {}))
                self.repository.save("RESEARCH_SUMMARIES", result.get("summary", {}))

                completed_event = {
                    "experiment_id": experiment.get("experiment_id"),
                    "model_name": experiment.get("model_name"),
                    "metrics": experiment.get("metrics"),
                    "benchmark_score": experiment.get("benchmark_score"),
                    "candidate_status": experiment.get("candidate_status"),

                    # ----------------------------------------------------------
                    # B9 P0-3:
                    # Layer 21 ExperimentRunner already produces the canonical
                    # candidate object as experiment["candidate_model"].
                    #
                    # Forward that exact object to Layer 22.
                    #
                    # DO NOT reconstruct or fabricate candidate metadata here.
                    # ----------------------------------------------------------
                    "candidate": experiment.get("candidate_model"),

                    # ----------------------------------------------------------
                    # B9 P0-3:
                    # Forward the historical dataset used by the research event.
                    #
                    # Layer 22 CanaryEvaluator consumes this for replay.
                    # ----------------------------------------------------------
                    "historical_dataset": payload.get("historical_data", []),
                }
                self.bus.publish_threadsafe("RESEARCH_COMPLETED_EVENT", completed_event)
            return result

    def register(self, registry: Any) -> None:
        registry.register("Layer21 ResearchManager", self)
