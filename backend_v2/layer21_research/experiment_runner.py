from __future__ import annotations

from threading import RLock
from typing import Any

from .architecture_comparator import ArchitectureComparator
from .candidate_model_manager import CandidateModelManager
from .dataset_builder import DatasetBuilder
from .hyperparameter_search import HyperparameterSearch
from .model_trainer import ModelTrainer
from .benchmark_engine import BenchmarkEngine


class ExperimentRunner:
    """Run offline research experiments."""

    def __init__(
        self,
        dataset_builder: DatasetBuilder | None = None,
        model_trainer: ModelTrainer | None = None,
        architecture_comparator: ArchitectureComparator | None = None,
        hyperparameter_search: HyperparameterSearch | None = None,
        candidate_model_manager: CandidateModelManager | None = None,
        benchmark_engine: BenchmarkEngine | None = None,
    ) -> None:
        self._lock = RLock()
        self.dataset_builder = dataset_builder or DatasetBuilder()
        self.model_trainer = model_trainer or ModelTrainer()
        self.architecture_comparator = architecture_comparator or ArchitectureComparator()
        self.hyperparameter_search = hyperparameter_search or HyperparameterSearch()
        self.candidate_model_manager = candidate_model_manager or CandidateModelManager()
        self.benchmark_engine = benchmark_engine or BenchmarkEngine()

    def run_experiment(self, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            data = self.dataset_builder.build_dataset(payload.get("payload", {}))
            trained_model = self.model_trainer.train_model(data, payload.get("payload", {}))
            comparison = self.architecture_comparator.compare(payload.get("payload", {}))
            hyperparameters = self.hyperparameter_search.search(payload.get("payload", {}))
            candidate = self.candidate_model_manager.store_candidate(trained_model, payload.get("payload", {}))
            benchmark = self.benchmark_engine.benchmark(trained_model, data)

            return {
                "experiment_id": payload.get("payload", {}).get("experiment_id", "research-1"),
                "model_name": trained_model.get("model_name"),
                "trained_model": trained_model,
                "architecture_results": comparison,
                "hyperparameter_results": hyperparameters,
                "candidate_model": candidate,
                "benchmark": benchmark,
                "metrics": trained_model.get("metrics"),
                "benchmark_score": benchmark.get("score"),
                "candidate_status": candidate.get("status"),
            }
