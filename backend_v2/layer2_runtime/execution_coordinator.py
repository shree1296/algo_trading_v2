"""ExecutionCoordinator — pipeline-aware engine orchestration.

Canonical home: ``layer2_runtime/`` (Layer 2 owns runtime orchestration).

Understands the canonical trading pipeline:
    Market Tick -> Feature -> Scanner -> Probability -> Brain -> Risk -> Capital -> Execution

This enables future skip / early-exit / parallel / latency / adaptive-routing
decisions WITHOUT changing engine code. For Phase 2 the coordinator runs stages
sequentially in dependency-first order, records per-stage latency, and lets a
stage opt out (``skip``) without breaking the chain.
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

#: Canonical pipeline stages in execution order (from governance dependency_graph).
PIPELINE_STAGES: List[str] = [
    "ENG.MARKET.DATA",
    "ENG.FEATURE",
    "ENG.SCANNER",
    "ENG.PROBABILITY",
    "ENG.BRAIN.AI",
    "ENG.RISK",
    "ENG.CAPITAL",
    "ENG.EXECUTION",
]


class StageResult:
    """Result of running a single pipeline stage."""

    def __init__(self, engine_id: str, started: float, finished: float, ok: bool,
                 skipped: bool = False, output: Any = None, error: str = "") -> None:
        self.engine_id = engine_id
        self.started = started
        self.finished = finished
        self.ok = ok
        self.skipped = skipped
        self.output = output
        self.error = error

    @property
    def latency_ms(self) -> float:
        return (self.finished - self.started) * 1000.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "engine_id": self.engine_id,
            "ok": self.ok,
            "skipped": self.skipped,
            "latency_ms": round(self.latency_ms, 3),
            "error": self.error,
        }


class ExecutionCoordinator:
    """Runs the pipeline stages in order, with per-stage metrics and skip."""

    def __init__(self, engine_registry: Any = None, stages: Optional[List[str]] = None) -> None:
        self._registry = engine_registry
        self._stages: List[str] = list(stages or PIPELINE_STAGES)
        self._skip: set[str] = set()
        self._results: List[StageResult] = []

    def set_registry(self, registry: Any) -> None:
        self._registry = registry

    def stages(self) -> List[str]:
        return list(self._stages)

    def set_stages(self, stages: List[str]) -> None:
        self._stages = list(stages)

    def skip_stage(self, engine_id: str) -> None:
        self._skip.add(engine_id)

    def unskip_stage(self, engine_id: str) -> None:
        self._skip.discard(engine_id)

    def _run_stage(self, engine_id: str, event: Dict[str, Any]) -> StageResult:
        started = time.monotonic()
        if engine_id in self._skip:
            return StageResult(engine_id, started, time.monotonic(), True, skipped=True)
        if self._registry is None:
            return StageResult(engine_id, started, time.monotonic(), False, error="no registry")
        adapter = self._registry.instantiate(engine_id)
        if adapter is None:
            return StageResult(engine_id, started, time.monotonic(), False, error="no adapter")
        try:
            output = adapter.process(event)
            return StageResult(engine_id, started, time.monotonic(), True, output=output)
        except Exception as exc:  # pragma: no cover - defensive
            return StageResult(engine_id, started, time.monotonic(), False, error=str(exc))

    def execute(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Run all stages against ``event``. Returns a structured summary."""
        self._results = []
        context: Dict[str, Any] = dict(event or {})
        for stage in self._stages:
            res = self._run_stage(stage, context)
            self._results.append(res)
            if res.output is not None and isinstance(res.output, dict):
                context.update(res.output)
            if not res.ok:
                # A stage failed: stop the pipeline (no downstream work).
                break
        return {
            "stages": [r.to_dict() for r in self._results],
            "completed": sum(1 for r in self._results if r.ok and not r.skipped),
            "skipped": sum(1 for r in self._results if r.skipped),
            "failed": sum(1 for r in self._results if not r.ok),
            "total_latency_ms": round(sum(r.latency_ms for r in self._results), 3),
        }

    def last_results(self) -> List[StageResult]:
        return list(self._results)

    def summary(self) -> Dict[str, Any]:
        return {
            "stages": self._stages,
            "skipped_stages": sorted(self._skip),
            "last_run": [r.to_dict() for r in self._results],
        }
