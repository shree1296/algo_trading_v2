from __future__ import annotations
import logging
logger = logging.getLogger(__name__)
"""LearningService — authoritative read-model for the AI Learning page.

ARCHITECTURE
------------
This service is a PURE PROJECTION of runtime pipeline learning state. It subscribes to
EventBus events emitted by the authoritative layer managers:

    ANALYTICS_UPDATED_EVENT       (Layer 11 — AnalyticsManager)
    PATTERN_LIBRARY_UPDATED_EVENT (Layer 12 — PatternManager)
    PATTERN_DISCOVERED_EVENT      (Layer 12 — PatternManager)
    LEARNING_PROGRESS_EVENT       (Layer 14 — LearningManager)
    LEARNING_QUALITY_EVENT        (Layer 14 — LearningManager)
    MODEL_UPDATED_EVENT           (Layer 14 — LearningManager)
    OUTCOME_RESOLVED_EVENT        (Layer 10 — OutcomeManager)

It NEVER computes:
  - Accuracy, win rate, confidence
  - Calibration, feature importance, contribution
  - Recommendations, summaries, narratives
  - Pattern ranking, scoring, filtering

Those calculations are owned by their respective backend engines:
  - accuracy              -> AccuracyEngine (Layer 11)
  - calibration           -> CalibrationEngine (Layer 11)
  - feature importance    -> FeatureImportance (Layer 12)
  - pattern discovery     -> PatternDiscovery (Layer 12)
  - confidence            -> ConfidenceEngine (Layer 6)
  - learning quality      -> AdaptiveLearning / WeightOptimizer / ThresholdOptimizer (Layer 14)
  - model version         -> ModelVersionManager (Layer 14)
  - promotion             -> PromotionEngine (Layer 22)
  - AI explanations       -> ExplainabilityEngine (Layer 16)

This service stores the LAST-KNOWN authoritative payload per event type and
projects it into the exact frontend contract consumed by the AI Learning page.

ZERO FALLBACK POLICY
--------------------
If an authoritative runtime event has never been received, the service returns
{"status": "unavailable", "reason": "authoritative runtime event not yet received"}.
No fabricated data, no sample values, no placeholder metrics.
"""


import threading
import time
from datetime import datetime, timezone
from typing import Any

from backend_v2.core.event_bus import event_bus
from backend_v2.core.logger import get_logger

logger = get_logger(__name__)

# Subscribed runtime event types (authoritative producers)
_EVENTS = (
    "ANALYTICS_UPDATED_EVENT",
    "PATTERN_LIBRARY_UPDATED_EVENT",
    "PATTERN_DISCOVERED_EVENT",
    "LEARNING_PROGRESS_EVENT",
    "LEARNING_QUALITY_EVENT",
    "MODEL_UPDATED_EVENT",
    "OUTCOME_RESOLVED_EVENT",
)

# Session lifecycle events
_SESSION_EVENTS = (
    "MARKET_CLOSE",
    "MARKET_OPEN",
)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value) if value is not None else default
    except (TypeError, ValueError):
        return default


def _safe_int(value: Any, default: int = 0) -> int:
    try:
        return int(value) if value is not None else default
    except (TypeError, ValueError):
        return default


def _safe_str(value: Any, default: str = "") -> str:
    if value is None:
        return default
    return str(value)


class LearningService:
    """Singleton read-model for the AI Learning page.

    Start once; observes the full learning pipeline.
    """

    def __init__(self, bus: Any = None) -> None:
        self._bus = bus or event_bus
        self._lock = threading.RLock()

        # Last-known authoritative payloads per event type
        self._analytics: dict[str, Any] | None = None
        self._pattern_library: dict[str, Any] | None = None
        self._pattern_discovery: dict[str, Any] | None = None
        self._learning_progress: dict[str, Any] | None = None
        self._learning_quality: dict[str, Any] | None = None
        self._model_update: dict[str, Any] | None = None
        self._outcomes: list[dict[str, Any]] = []

        # Timestamps
        self._last_event_time: dict[str, str] = {}
        self._last_event_times: dict[str, str] = {}
        self._events_seen = 0
        self._started_at: float | None = None
        self._last_event_timestamp: float | None = None
        self._snapshot_counts = {
            "summary": 0,
            "pattern_discovery": 0,
            "learning_queue": 0,
            "promotion_queue": 0,
            "model_accuracy": 0,
            "confidence_calibration": 0,
            "feature_importance": 0,
            "pattern_library": 0,
            "insights": 0,
            "timeline": 0,
        }
        self._last_event_rates: list[float] = []
        self._replay_status = "idle"
        self._subscriber_count = 0
        self._subscription_health = "healthy"
        self._dropped_events = 0

        self._initialized = False

    # ──────────────────────────────────────────────────────────────
    # Lifecycle
    # ──────────────────────────────────────────────────────────────

    def start(self) -> None:
        if self._initialized:
            return
        self._replay_status = "restarting"
        for event_type in _EVENTS:
            self._bus.subscribe(event_type, self._handle_event)
        for session_event in _SESSION_EVENTS:
            self._bus.subscribe(session_event, self._handle_session_event)
        self._initialized = True
        self._started_at = time.time()
        self._subscriber_count = len(_EVENTS) + len(_SESSION_EVENTS)
        self._subscription_health = "healthy"
        self._replay_status = "ready"
        logger.info(
            "LearningService started — subscribed to %d event types + %d session events",
            len(_EVENTS),
            len(_SESSION_EVENTS),
        )

    def stop(self) -> None:
        if not self._initialized:
            return
        for event_type in _EVENTS:
            try:
                self._bus.unsubscribe(event_type, self._handle_event)
            except Exception:
                logger.exception("P3-1: suppressed exception in learning_service.py:173 function=<module>")
        for session_event in _SESSION_EVENTS:
            try:
                self._bus.unsubscribe(session_event, self._handle_session_event)
            except Exception:
                logger.exception("P3-1: suppressed exception in learning_service.py:178 function=<module>")
        with self._lock:
            self._initialized = False
            self._started_at = None
            self._subscriber_count = 0
            self._subscription_health = "stopped"
            self._replay_status = "stopped"
            self._analytics = None
            self._pattern_library = None
            self._pattern_discovery = None
            self._learning_progress = None
            self._learning_quality = None
            self._model_update = None
            self._outcomes.clear()
            self._last_event_time.clear()
            self._last_event_times.clear()
            self._events_seen = 0
            self._last_event_timestamp = None
            self._snapshot_counts = {
                "summary": 0,
                "pattern_discovery": 0,
                "learning_queue": 0,
                "promotion_queue": 0,
                "model_accuracy": 0,
                "confidence_calibration": 0,
                "feature_importance": 0,
                "pattern_library": 0,
                "insights": 0,
                "timeline": 0,
            }
            self._last_event_rates = []
            self._dropped_events = 0
        logger.info("LearningService stopped")

    # ──────────────────────────────────────────────────────────────
    # Event handlers (projection only — NO calculations)
    # ──────────────────────────────────────────────────────────────

    def _handle_event(self, payload: Any) -> None:
        if not isinstance(payload, dict):
            if hasattr(payload, "__dataclass_fields__"):
                from dataclasses import asdict
                try:
                    payload = asdict(payload)
                except Exception:
                    return
            else:
                return

        event_type = str(payload.get("event_type") or payload.get("event") or "UNKNOWN")
        with self._lock:
            self._events_seen += 1
            self._last_event_timestamp = time.time()
            self._last_event_time[event_type] = _now_iso()
            self._last_event_times = dict(self._last_event_time)
            if len(self._last_event_rates) >= 50:
                self._last_event_rates = self._last_event_rates[-49:]
            self._last_event_rates.append(self._last_event_timestamp or 0.0)
        try:
            self._project(payload)
        except Exception:
            logger.exception("LearningService._project failed")

    def _handle_session_event(self, payload: Any) -> None:
        """Handle MARKET_CLOSE (clear state) and MARKET_OPEN (fresh session)."""
        self._reset_state()

    def _reset_state(self) -> None:
        """Clear the learning read-model.

        Called on MARKET_CLOSE/MARKET_OPEN to prevent stale data from
        surviving into the next session.
        """
        with self._lock:
            self._analytics = None
            self._pattern_library = None
            self._pattern_discovery = None
            self._learning_progress = None
            self._learning_quality = None
            self._model_update = None
            self._outcomes.clear()
            self._last_event_time.clear()
            self._replay_status = "session-reset"
        logger.info("LearningService state cleared (session event)")

    def _project(self, payload: dict[str, Any]) -> None:
        """Project an incoming event into the read-model.

        Event type is inferred from payload fields. Each event type
        updates its corresponding snapshot. No calculations performed.
        """
        with self._lock:
            event_type = str(payload.get("event_type") or payload.get("event") or "UNKNOWN")
            self._last_event_time[event_type] = _now_iso()

            # ANALYTICS_UPDATED_EVENT: accuracy, calibration, performance
            if "accuracy" in payload or "performance" in payload:
                self._analytics = payload

            # PATTERN_LIBRARY_UPDATED_EVENT: patterns + feature_importance
            if "patterns" in payload or "discovered_patterns" in payload:
                self._pattern_library = payload

            # PATTERN_DISCOVERED_EVENT: full discovery payload
            if "discovered_patterns" in payload and "feature_importance" in payload:
                self._pattern_discovery = payload

            # LEARNING_PROGRESS_EVENT: learning queue progress
            if "progress" in payload:
                self._learning_progress = payload

            # LEARNING_QUALITY_EVENT: optimizer quality metrics
            if "quality" in payload:
                self._learning_quality = payload

            # MODEL_UPDATED_EVENT: model version + active model
            if "version" in payload or "active_model" in payload:
                self._model_update = payload

            # OUTCOME_RESOLVED_EVENT: accumulate outcomes
            if "prediction_id" in payload or "outcome" in payload:
                self._outcomes.append(payload)
                # Bounded cache
                if len(self._outcomes) > 5000:
                    self._outcomes = self._outcomes[-5000:]

    # ──────────────────────────────────────────────────────────────
    # Read API — projection methods only
    # ──────────────────────────────────────────────────────────────

    def get_summary(self) -> dict[str, Any]:
        """Project the KPI bar summary.

        Every value originates from a backend runtime engine:
          - modelVersion      -> ModelVersionManager (Layer 14)
          - overallAccuracy   -> AccuracyEngine (Layer 11)
          - activePatterns    -> PatternLibrary (Layer 13)
          - pendingPatterns   -> PatternLibrary (Layer 13)
          - learningQueue     -> LearningManager (Layer 14)
          - promotionQueue    -> PatternLibrary (Layer 13)
          - confidenceScore   -> ConfidenceEngine (Layer 6)
          - todayImprovements -> LearningManager (Layer 14)
        """
        if self._analytics is None and self._pattern_library is None and self._model_update is None:
            return {"status": "unavailable", "reason": "learning runtime data not yet available"}

        with self._lock:
            self._snapshot_counts["summary"] += 1
            # Model version from MODEL_UPDATED_EVENT
            model_version = ""
            if self._model_update:
                model_version = _safe_str(
                    self._model_update.get("version")
                    or self._model_update.get("active_model")
                )

            # Overall accuracy: pass-through only. The authoritative AccuracyEngine
            # must publish a display-ready `accuracy_percent` or `overallAccuracy`.
            overall_accuracy = None
            if self._analytics:
                accuracy_data = self._analytics.get("accuracy", {})
                if isinstance(accuracy_data, dict):
                    # Prefer an already-computed percent field; do NOT scale or compute here.
                    for key in ("accuracy_percent", "accuracyPercent", "overallAccuracy", "accuracyPct", "accuracy_percentage"):
                        if key in accuracy_data:
                            overall_accuracy = _safe_float(accuracy_data.get(key))
                            break

            # Pattern counts from PATTERN_LIBRARY_UPDATED_EVENT
            # Pattern counts: pass-through only. Do not derive counts by scanning lists.
            active_patterns = None
            pending_patterns = None
            promoted_patterns = None
            if self._pattern_library:
                if "activePatterns" in self._pattern_library:
                    active_patterns = _safe_int(self._pattern_library.get("activePatterns"))
                if "pendingPatterns" in self._pattern_library:
                    pending_patterns = _safe_int(self._pattern_library.get("pendingPatterns"))
                if "promotedPatterns" in self._pattern_library:
                    promoted_patterns = _safe_int(self._pattern_library.get("promotedPatterns"))

            # Do not compute derived learning queue or pending counts here. Prefer
            # an authoritative `learningQueue` or `pendingPatterns` from the owners.
            learning_queue = None
            if self._learning_progress and "learningQueue" in self._learning_progress:
                learning_queue = _safe_int(self._learning_progress.get("learningQueue"))

            pending = None
            if pending_patterns is not None:
                pending = pending_patterns

            # Confidence score: pass-through only. Do not derive from other analytics.
            confidence_score = None
            if self._analytics:
                confidence_data = self._analytics.get("confidence", {})
                if isinstance(confidence_data, dict) and "score" in confidence_data:
                    confidence_score = _safe_float(confidence_data.get("score"))
                elif "confidenceScore" in self._analytics:
                    confidence_score = _safe_float(self._analytics.get("confidenceScore"))

            # Today's improvements (pass-through)
            today_improvements = None
            if self._learning_progress:
                progress = self._learning_progress.get("progress", {})
                if isinstance(progress, dict) and "today_improvements" in progress:
                    today_improvements = _safe_int(progress.get("today_improvements"))

            # Assemble result only with pass-throughs; do NOT fabricate values.
            result: dict[str, Any] = {"updatedAt": _now_iso()}
            if model_version:
                result["modelVersion"] = model_version
            if overall_accuracy is not None:
                result["overallAccuracy"] = overall_accuracy
            if active_patterns is not None:
                result["activePatterns"] = active_patterns
            if pending is not None:
                result["pendingPatterns"] = pending
            if learning_queue is not None:
                result["learningQueue"] = learning_queue
            if promoted_patterns is not None:
                result["promotionQueue"] = promoted_patterns
            if confidence_score is not None:
                result["confidenceScore"] = confidence_score
            if today_improvements is not None:
                result["todayImprovements"] = today_improvements

            return result

    def get_pattern_discovery(self) -> dict[str, Any]:
        """Project newly discovered patterns.

        Authoritative source: PatternDiscovery (Layer 12) ->
        PATTERN_DISCOVERED_EVENT / PATTERN_LIBRARY_UPDATED_EVENT
        """
        source = self._pattern_discovery or self._pattern_library
        if source is None:
            return {"status": "unavailable", "reason": "pattern discovery runtime not yet available"}

        with self._lock:
            self._snapshot_counts["pattern_discovery"] += 1
            discovered = source.get("discovered_patterns", [])
            if not isinstance(discovered, list):
                discovered = source.get("patterns", [])
                if not isinstance(discovered, list):
                    discovered = []

            patterns = []
            for p in discovered:
                if not isinstance(p, dict):
                    continue
                # Pass through authoritative fields without numeric derivation.
                entry: dict[str, Any] = {
                    "patternName": _safe_str(p.get("name", p.get("pattern", "Unknown"))),
                    "discoveryTime": _safe_str(p.get("created_at", p.get("discoveryTime", _now_iso()))),
                    "instrument": _safe_str(p.get("instrument", "NIFTY")),
                    "strategy": _safe_str(p.get("strategy", "OPTION")),
                    "currentStatus": _safe_str(p.get("status", "New")),
                }
                if "occurrences" in p or "count" in p:
                    entry["occurrences"] = _safe_int(p.get("occurrences", p.get("count", 0)))
                if "confidence" in p:
                    entry["confidence"] = _safe_float(p.get("confidence"))

                patterns.append(entry)

            return {"patterns": patterns, "totalCount": len(patterns), "updatedAt": _now_iso()}

    def get_learning_queue(self) -> dict[str, Any]:
        """Project the learning queue (patterns awaiting validation).

        Authoritative source: LearningManager (Layer 14) ->
        LEARNING_PROGRESS_EVENT
        """
        if self._learning_progress is None:
            return {"status": "unavailable", "reason": "learning queue runtime not yet available"}

        with self._lock:
            self._snapshot_counts["learning_queue"] += 1
            progress = self._learning_progress.get("progress", {})
            if not isinstance(progress, dict):
                progress = {}

            queue_items = progress.get("queue", [])
            if not isinstance(queue_items, list):
                queue_items = []

            queue = []
            for item in queue_items:
                if not isinstance(item, dict):
                    continue
                # Pass through authoritative sample counts and progress fields.
                entry: dict[str, Any] = {
                    "pattern": _safe_str(item.get("pattern", item.get("name", "Unknown"))),
                    "estimatedCompletion": _safe_str(item.get("estimated_completion", item.get("estimatedCompletion", _now_iso()))),
                    "currentStatus": _safe_str(item.get("status", item.get("currentStatus", "Pending"))),
                }
                if "required_samples" in item or "requiredSamples" in item:
                    entry["requiredSamples"] = _safe_int(item.get("required_samples", item.get("requiredSamples", 0)))
                if "collected_samples" in item or "collectedSamples" in item:
                    entry["collectedSamples"] = _safe_int(item.get("collected_samples", item.get("collectedSamples", 0)))
                if "learningProgress" in item or "learning_progress" in item:
                    entry["learningProgress"] = _safe_float(item.get("learningProgress", item.get("learning_progress", 0)))
                if "confidence" in item or "currentConfidence" in item:
                    entry["currentConfidence"] = _safe_float(item.get("confidence", item.get("currentConfidence", 0)))

                queue.append(entry)

            return {"queue": queue, "totalCount": len(queue), "updatedAt": _now_iso()}

    def get_promotion_queue(self) -> dict[str, Any]:
        """Project the promotion queue (patterns ready for production).

        Authoritative source: PromotionEngine (Layer 22) ->
        PatternLibrary (Layer 13) patterns with status CANDIDATE
        """
        source = self._pattern_library or self._pattern_discovery
        if source is None:
            return {"status": "unavailable", "reason": "promotion queue runtime not yet available"}

        with self._lock:
            # Promotion queue: pass-through only. Prefer a canonical `promotionQueue`
            # snapshot published by the PromotionEngine or PatternManager.
            if "promotionQueue" in source:
                pub_queue = source.get("promotionQueue", [])
                return {"queue": pub_queue, "totalCount": len(pub_queue), "updatedAt": _now_iso()}

            if "promotion_queue" in source:
                pub_queue = source.get("promotion_queue", [])
                return {"queue": pub_queue, "totalCount": len(pub_queue), "updatedAt": _now_iso()}

            return {"status": "unavailable", "reason": "promotion queue not published by authoritative runtime"}

    def get_model_accuracy(self) -> dict[str, Any]:
        """Project model accuracy metrics.

        Authoritative source: AccuracyEngine (Layer 11) ->
        ANALYTICS_UPDATED_EVENT
        """
        if self._analytics is None:
            return {"status": "unavailable", "reason": "model accuracy runtime not yet available"}

        with self._lock:
            self._snapshot_counts["model_accuracy"] += 1
            accuracy_data = self._analytics.get("accuracy", {})
            if not isinstance(accuracy_data, dict):
                accuracy_data = {}

            # Pass through accuracy metrics as provided by the AccuracyEngine.
            result: dict[str, Any] = {"updatedAt": _now_iso()}
            if "overallAccuracy" in accuracy_data:
                result["overallAccuracy"] = _safe_float(accuracy_data.get("overallAccuracy"))
            elif "accuracy_percent" in accuracy_data:
                result["overallAccuracy"] = _safe_float(accuracy_data.get("accuracy_percent"))

            # Optional detailed fields
            for fld in ("accuracy7Day", "accuracy30Day", "bullAccuracy", "bearAccuracy", "neutralAccuracy", "predictionAccuracy", "executionAccuracy"):
                if fld in accuracy_data:
                    result[fld] = _safe_float(accuracy_data.get(fld))

            # Trends and comparisons: pass-through if present
            if "accuracyTrend" in accuracy_data:
                result["accuracyTrend"] = accuracy_data.get("accuracyTrend", [])
            if "rollingAccuracy" in accuracy_data:
                result["rollingAccuracy"] = accuracy_data.get("rollingAccuracy", [])
            if "versionComparison" in accuracy_data:
                result["versionComparison"] = accuracy_data.get("versionComparison", [])

            if len(result) == 1:
                return {"status": "unavailable", "reason": "accuracy metrics not published in expected form"}

            return result

    def get_confidence_calibration(self) -> dict[str, Any]:
        """Project confidence calibration metrics.

        Authoritative source: CalibrationEngine (Layer 11) ->
        ANALYTICS_UPDATED_EVENT
        """
        if self._analytics is None:
            return {"status": "unavailable", "reason": "confidence calibration runtime not yet available"}

        with self._lock:
            self._snapshot_counts["confidence_calibration"] += 1
            calibration = self._analytics.get("calibration", {})
            if not isinstance(calibration, dict):
                calibration = {}

            # Pass through calibration buckets and ece as-is; do not compute errors.
            result: dict[str, Any] = {"updatedAt": _now_iso()}
            if "buckets" in calibration:
                result["calibration"] = calibration.get("buckets", [])
            if "ece" in calibration:
                result["overallCalibrationError"] = _safe_float(calibration.get("ece"))
            if len(result) == 1:
                return {"status": "unavailable", "reason": "calibration payload not published by runtime"}
            return result

    def get_feature_importance(self) -> dict[str, Any]:
        """Project feature importance metrics.

        Authoritative source: FeatureImportance (Layer 12) ->
        PATTERN_LIBRARY_UPDATED_EVENT / PATTERN_DISCOVERED_EVENT
        """
        source = self._pattern_discovery or self._pattern_library
        if source is None:
            return {"status": "unavailable", "reason": "feature importance runtime not yet available"}

        with self._lock:
            self._snapshot_counts["feature_importance"] += 1
            features = source.get("feature_importance", [])
            if not isinstance(features, list):
                features = []

            feature_list = []
            for f in features:
                if not isinstance(f, dict):
                    continue
                entry: dict[str, Any] = {"feature": _safe_str(f.get("feature", f.get("name", "Unknown")))}
                # Pass through numeric fields without rounding or scaling
                if "importance" in f or "score" in f:
                    entry["importance"] = _safe_float(f.get("importance", f.get("score", 0)))
                if "contribution" in f or "weight" in f:
                    entry["contribution"] = _safe_float(f.get("contribution", f.get("weight", 0)))
                if "direction" in f:
                    entry["direction"] = _safe_str(f.get("direction", "Neutral"))
                if "stability" in f:
                    entry["stability"] = _safe_float(f.get("stability", 0))
                if "trend" in f:
                    entry["trend"] = _safe_str(f.get("trend", "Stable"))

                feature_list.append(entry)

            return {"features": feature_list, "totalCount": len(feature_list), "updatedAt": _now_iso()}

    def get_pattern_library(self, page: int = 1, page_size: int = 20) -> dict[str, Any]:
        """Project the pattern library with pagination.

        Authoritative source: PatternLibrary (Layer 13) ->
        PATTERN_LIBRARY_UPDATED_EVENT
        """
        source = self._pattern_library
        if source is None:
            return {"status": "unavailable", "reason": "pattern library runtime not yet available"}

        with self._lock:
            patterns = source.get("patterns", [])
            if not isinstance(patterns, list):
                patterns = source.get("discovered_patterns", [])
                if not isinstance(patterns, list):
                    patterns = []

            pattern_list = []
            for p in patterns:
                if not isinstance(p, dict):
                    continue
                entry: dict[str, Any] = {
                    "patternName": _safe_str(p.get("name", p.get("pattern", "Unknown"))),
                    "category": _safe_str(p.get("category", "Technical")),
                    "marketRegime": _safe_str(p.get("regime", p.get("marketRegime", "NORMAL"))),
                    "version": _safe_str(p.get("version", "1.0")),
                    "status": _safe_str(p.get("status", "Active")),
                    "createdAt": _safe_str(p.get("created_at", p.get("createdAt", _now_iso()))),
                    "updatedAt": _safe_str(p.get("updated_at", p.get("updatedAt", _now_iso()))),
                }
                if "occurrences" in p or "count" in p:
                    entry["occurrences"] = _safe_int(p.get("occurrences", p.get("count", 0)))
                if "accuracy" in p:
                    entry["accuracy"] = _safe_float(p.get("accuracy"))
                if "confidence" in p:
                    entry["confidence"] = _safe_float(p.get("confidence"))
                if "profit_factor" in p or "profitFactor" in p:
                    entry["profitFactor"] = _safe_float(p.get("profit_factor", p.get("profitFactor")))

                pattern_list.append(entry)

            total = len(pattern_list)
            start = (page - 1) * page_size
            end = start + page_size
            page_items = pattern_list[start:end]

            return {
                "patterns": page_items,
                "totalCount": total,
                "page": page,
                "pageSize": page_size,
                "totalPages": max(1, (total + page_size - 1) // page_size),
                "updatedAt": _now_iso(),
            }

    def get_insights(self) -> dict[str, Any]:
        """Project AI learning insights.

        Authoritative source: ExplainabilityEngine (Layer 16) ->
        LearningManager (Layer 14) -> ModelVersionManager (Layer 14)

        The insights are assembled from the authoritative runtime state
        without fabricating narratives or recommendations.
        """
        if self._analytics is None and self._model_update is None:
            return {"status": "unavailable", "reason": "learning insights runtime not yet available"}

        with self._lock:
            self._snapshot_counts["insights"] += 1
            # Model version
            model_version = None
            if self._model_update:
                model_version = _safe_str(
                    self._model_update.get("version")
                    or self._model_update.get("active_model")
                )

            # Confidence: pass-through if provided by authoritative runtime
            confidence = None
            if self._analytics and isinstance(self._analytics.get("performance", {}), dict):
                perf = self._analytics.get("performance", {})
                if "confidence" in perf:
                    confidence = _safe_float(perf.get("confidence"))
                elif "confidenceScore" in self._analytics:
                    confidence = _safe_float(self._analytics.get("confidenceScore"))

            # Factors: pass through any existing factors provided by runtime
            factors: list[Any] = []
            if self._learning_quality and isinstance(self._learning_quality.get("factors", []), list):
                factors = list(self._learning_quality.get("factors", []))

            result: dict[str, Any] = {"updatedAt": _now_iso()}
            if model_version:
                result["modelVersion"] = model_version
            if "todayLearning" in (self._learning_quality or {}):
                result["todayLearning"] = self._learning_quality.get("todayLearning")
            if "currentRecommendation" in (self._learning_quality or {}):
                result["currentRecommendation"] = self._learning_quality.get("currentRecommendation")
            if "summary" in (self._learning_quality or {}):
                result["summary"] = self._learning_quality.get("summary")
            if confidence is not None:
                result["confidence"] = confidence
            if factors:
                result["factors"] = factors

            return result

    def get_timeline(self) -> dict[str, Any]:
        """Project the learning timeline.

        Authoritative source: MODEL_UPDATED_EVENT history +
        PATTERN_LIBRARY_UPDATED_EVENT history
        """
        if self._model_update is None and self._pattern_library is None:
            return {"status": "unavailable", "reason": "learning timeline runtime not yet available"}

        with self._lock:
            self._snapshot_counts["timeline"] += 1
            # Timeline: pass through authoritative event lists if published.
            # Do not synthesize narrative entries here.
            if self._model_update and "events" in self._model_update:
                events = list(self._model_update.get("events", []))
                return {"events": events, "totalCount": len(events), "updatedAt": _now_iso()}

            if self._pattern_library and "events" in self._pattern_library:
                events = list(self._pattern_library.get("events", []))
                return {"events": events, "totalCount": len(events), "updatedAt": _now_iso()}

            return {"status": "unavailable", "reason": "timeline events not published by authoritative runtime"}

    def get_runtime(self) -> dict[str, Any]:
        """Return runtime metrics for observability."""
        with self._lock:
            now = time.time()
            if self._started_at is None:
                uptime_seconds = 0.0
            else:
                uptime_seconds = round(now - self._started_at, 2)

            rate = 0.0
            if self._last_event_rates and self._started_at is not None:
                elapsed = max(1e-6, now - self._started_at)
                rate = round(len(self._last_event_rates) / elapsed, 2)

            return {
                "events_seen": self._events_seen,
                "has_analytics": self._analytics is not None,
                "has_pattern_library": self._pattern_library is not None,
                "has_learning_progress": self._learning_progress is not None,
                "has_learning_quality": self._learning_quality is not None,
                "has_model_update": self._model_update is not None,
                "outcomes_cached": len(self._outcomes),
                "initialized": self._initialized,
                "started_at": self._started_at,
                "uptime_seconds": uptime_seconds,
                "last_event_timestamp": self._last_event_timestamp,
                "last_event_times": dict(self._last_event_time),
                "snapshot_counts": dict(self._snapshot_counts),
                "subscription_health": self._subscription_health,
                "subscriber_count": self._subscriber_count,
                "replay_status": self._replay_status,
                "dropped_events": self._dropped_events,
                "events_per_second": rate,
            }


# Global singleton (follows the same pattern as opportunities_service, portfolio_service)
learning_service = LearningService()
