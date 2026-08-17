from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any

from backend_v2.core.event_bus import event_bus
from backend_v2.core.logger import get_logger
from backend_v2.core.trace_id_service import trace_id_service

from .probability_engine import ProbabilityEngine


logger = get_logger(__name__)


class ProbabilityManager:
    """Own the Layer 6 runtime and publish probability updates.

    Tracks pipeline counters for production observability:
      - candidate_received  : total SCANNER_CANDIDATE_EVENT messages
      - candidate_rejected  : non-dict payloads discarded
      - candidate_failed    : exceptions raised during scoring
      - probability_generated : succeeded score_candidate() calls
      - probability_published: PROBABILITY_UPDATED_EVENT published
    """

    def __init__(
        self,
        bus: Any = None,
        probability_engine: ProbabilityEngine | None = None,
    ) -> None:

        self.bus = bus or event_bus

        if probability_engine is None:
            raise RuntimeError(
                "ProbabilityManager requires an injected ProbabilityEngine from LifecycleManager."
            )

        self.probability_engine = probability_engine
        self._initialized = False
        self._candidate_received_count = 0
        self._candidate_rejected_count = 0
        self._candidate_failed_count = 0
        self._probability_generated_count = 0
        self._probability_published_count = 0
        self._last_symbol = None
        self._last_candidate_id = None
        self._last_trace_id = None
        self._last_timestamp = None
        self._last_error = None

    def _trace_pipeline_event(self, stage: str, count: int, symbol: Any = None, timestamp: Any = None) -> None:
        logger.info(
            "TRACE stage=%s count=%s last_symbol=%s timestamp=%s",
            stage,
            count,
            symbol or "-",
            timestamp or datetime.now(timezone.utc).isoformat(),
        )

    def initialize(self) -> None:
        if self._initialized:
            return
        self.bus.subscribe("SCANNER_CANDIDATE_EVENT", self.handle_candidate)
        self._initialized = True
        logger.info(
            "ProbabilityManager initialized (engine_id=%s, subscriber_count=1)",
            id(self.probability_engine),
        )

    def handle_candidate(self, payload: dict[str, Any]) -> None:
        if not isinstance(payload, dict):
            self._candidate_rejected_count += 1
            logger.warning("Layer 6 rejected non-dict payload: %s", type(payload).__name__)
            return

        self._candidate_received_count += 1

        # ── Extract instrument and symbol ──────────────────────────
        instrument = payload.get("instrument")
        if instrument is None:
            symbol = payload.get("symbol", "UNKNOWN")
            instrument = None
        else:
            symbol = instrument.get("symbol", "UNKNOWN")

        candidate_id = payload.get("candidate_id")
        trace_id = payload.get("trace_id") or trace_id_service.ensure_id()

        self._last_symbol = symbol
        self._last_candidate_id = candidate_id
        self._last_trace_id = trace_id
        self._last_timestamp = payload.get("timestamp") or payload.get("metadata", {}).get("timestamp")
        self._trace_pipeline_event("layer6.candidate_received", self._candidate_received_count, self._last_symbol, self._last_timestamp)
        logger.info("Layer 6 received SCANNER_CANDIDATE_EVENT for %s (candidate=%s, trace=%s, score=%s)",
                    symbol, candidate_id, trace_id, payload.get("score"))

        _t0 = time.perf_counter()
        try:
            result = self.probability_engine.score_candidate(payload)
        except Exception as exc:
            self._candidate_failed_count += 1
            self._last_error = str(exc)
            logger.exception("Layer 6 score_candidate failed for %s: %s", symbol, exc)
            return

        latency_ms = round((time.perf_counter() - _t0) * 1000.0, 3)

        self._probability_generated_count += 1
        self._trace_pipeline_event("layer6.probability_generated", self._probability_generated_count, result.get("symbol") or symbol, result.get("timestamp") or self._last_timestamp)

        # ── Preserve instrument and metadata ──────────────────────────
        if instrument is not None and "instrument" not in result:
            result["instrument"] = instrument

        if "underlying_metadata" in payload:
            result["underlying_metadata"] = payload["underlying_metadata"]

        if "feature_metadata" in payload:
            result["feature_metadata"] = payload["feature_metadata"]

        # ── Preserve scanner_score end-to-end ──────────────────────
        scanner_score = payload.get("scanner_score")
        if scanner_score is not None:
            result["scanner_score"] = scanner_score

        # ── Enrich with pipeline metadata ──────────────────────────
        result["trace_id"] = trace_id
        result["latency_ms"] = latency_ms
        result["layer"] = "LAYER6"
        result["engine"] = "ProbabilityEngine"
        result["generated_at"] = datetime.now(timezone.utc).isoformat()

        self._probability_published_count += 1
        self.bus.publish_threadsafe("PROBABILITY_UPDATED_EVENT", result)
        self._trace_pipeline_event(
            "layer6.PROBABILITY_UPDATED_EVENT_published",
            self._probability_published_count,
            result.get("symbol") or symbol,
            result.get("timestamp") or self._last_timestamp,
        )

    def get_runtime(self) -> dict[str, Any]:
        """Return pipeline metrics for production observability."""
        return {
            "candidate_received": self._candidate_received_count,
            "candidate_rejected": self._candidate_rejected_count,
            "candidate_failed": self._candidate_failed_count,
            "probability_generated": self._probability_generated_count,
            "probability_published": self._probability_published_count,
            "last_symbol": self._last_symbol,
            "last_candidate_id": self._last_candidate_id,
            "last_trace_id": self._last_trace_id,
            "last_error": self._last_error,
        }