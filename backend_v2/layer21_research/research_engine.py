from __future__ import annotations

from threading import RLock
from typing import Any

from .architecture_comparator import ArchitectureComparator
from .candidate_model_manager import CandidateModelManager
from .dataset_builder import DatasetBuilder
from .experiment_runner import ExperimentRunner
from .hyperparameter_search import HyperparameterSearch
from .model_trainer import ModelTrainer
from .benchmark_engine import BenchmarkEngine
from .research_summary import ResearchSummary
from .research_validator import ResearchValidator


class ResearchEngine:
    """Execute research experiments and summarize results."""

    def __init__(
        self,
        validator: ResearchValidator | None = None,
        runner: ExperimentRunner | None = None,
        summary: ResearchSummary | None = None,
    ) -> None:
        self._lock = RLock()
        self.validator = validator or ResearchValidator()
        self.runner = runner or ExperimentRunner(
            dataset_builder=DatasetBuilder(),
            model_trainer=ModelTrainer(),
            architecture_comparator=ArchitectureComparator(),
            hyperparameter_search=HyperparameterSearch(),
            candidate_model_manager=CandidateModelManager(),
            benchmark_engine=BenchmarkEngine(),
        )
        self.summary = summary or ResearchSummary()

    def execute_research(self, payload: dict[str, Any] | None) -> dict[str, Any]:
        with self._lock:
            if not self.validator.validate(payload):
                return {"valid": False, "reason": "invalid research payload"}

            result = self.runner.run_experiment(payload)
            summary = self.summary.summarize(result)
            return {
                "valid": True,
                "result": result,
                "summary": summary,
            }
