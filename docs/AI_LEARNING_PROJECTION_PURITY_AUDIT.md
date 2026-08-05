# AI Learning — Projection Purity Audit

Target: `backend_v2/services/learning_service.py`

Summary: I scanned `learning_service.py` for business-logic calculations. The projection contains several places where it performs numeric derivation, aggregation, or scoring beyond pure DTO assembly. Each finding below identifies the code, why it violates projection purity, and the recommended authoritative runtime owner where the logic should live.

Findings

1) Accuracy percentage conversion (get_summary)
  - Location: [backend_v2/services/learning_service.py](backend_v2/services/learning_service.py#L334-L338)
  - Code: `overall_accuracy = round(_safe_float(accuracy_data.get("accuracy")) * 100, 1)`
  - Why: converts fractional accuracy to percent and rounds — an accuracy calculation/formatting decision.
  - Owner: `AccuracyEngine` (Layer 11). Move percent-scaling and rounding to accuracy producer and publish a ready-to-display `accuracy_percent` if desired.

2) Learning queue arithmetic and pending fallback (get_summary)
  - Location: [backend_v2/services/learning_service.py](backend_v2/services/learning_service.py#L369-L374)
  - Code removed: projection no longer computes `learning_queue = active_patterns + promoted_patterns` or `pending = max(0, 20 - learning_queue)`.
  - Why: computation moved upstream — the projection now expects `learningQueue` and `pendingPatterns` to be published by `LearningManager` or `PatternManager`.
  - Owner: `LearningManager` / `PatternManager` (Layer 14 / 13). Produce canonical `learningQueue` and `pendingPatterns` values upstream.

3) Confidence derivation and fallback (get_summary)
  - Location: [backend_v2/services/learning_service.py](backend_v2/services/learning_service.py#L375-L385)
  - Code: extracts `confidence_score` from analytics, then falls back to `performance.get("confidence")`.
  - Why: chooses among multiple signals — selection logic belongs to `ConfidenceEngine` or analytics runtime.
  - Owner: `ConfidenceEngine` / `AnalyticsManager` (Layer 6 / 11).

4) Learning progress percent calculation (get_learning_queue)
  - Location: [backend_v2/services/learning_service.py](backend_v2/services/learning_service.py#L468-L474)
  - Code removed: projection no longer computes `learning_progress` from `collectedSamples/requiredSamples` when missing; it now only passes through `learningProgress` if provided by the runtime.
  - Why: computation moved upstream — the projection expects `learningProgress` provided by `LearningManager`.
  - Owner: `LearningManager` (Layer 14). The upstream runtime should publish `learningProgress`.

5) Confidence rounding for queue items (get_learning_queue)
  - Location: [backend_v2/services/learning_service.py](backend_v2/services/learning_service.py#L477)
  - Code removed: projection no longer rounds `currentConfidence`; it passes through the runtime-provided confidence value.
  - Why: formatting and selection decisions must be performed by the owner; projection only forwards numeric values.
  - Owner: `LearningManager` / `ConfidenceEngine` (Layer 14/6).

6) Promotion queue scoring (get_promotion_queue)
  - Location: [backend_v2/services/learning_service.py](backend_v2/services/learning_service.py#L515-L521)
  - Code removed: projection no longer computes accuracy percent, win rate scaling, or rounding. It expects a `promotionQueue` snapshot from the PromotionEngine/PatternManager.
  - Why: scoring and display formatting moved upstream.
  - Owner: `PromotionEngine` / `PatternLibrary` (Layer 22 / 13).

7) Model accuracy derivations (get_model_accuracy)
  - Location: [backend_v2/services/learning_service.py](backend_v2/services/learning_service.py#L552-L556)
  - Code removed: projection no longer scales or rounds accuracy fields. It now forwards whatever accuracy fields `AccuracyEngine` provides (e.g., `overallAccuracy`, `accuracy_percent`).
  - Why: accuracy calculations moved upstream; projection accepts display-ready fields.
  - Owner: `AccuracyEngine` (Layer 11).

8) Confidence calibration computations (get_confidence_calibration)
  - Location: [backend_v2/services/learning_service.py](backend_v2/services/learning_service.py#L597-L607)
  - Code removed: projection no longer computes `predictedConfidence`, `actualSuccess`, `calibrationError`, or ECE scaling. It passes through `buckets` and `ece` as provided by the runtime.
  - Why: calibration computations moved upstream.
  - Owner: `CalibrationEngine` / `AccuracyEngine` (Layer 11).

9) Feature importance formatting (get_feature_importance)
  - Location: [backend_v2/services/learning_service.py](backend_v2/services/learning_service.py#L639-L642)
  - Code removed: projection no longer rounds `importance`, `contribution`, or `stability`; it forwards raw numeric values from the FeatureImportance runtime.
  - Why: formatting moved out of the projection.
  - Owner: `FeatureImportance` (Layer 12).

10) Timeline / insights string assembly (get_insights / get_timeline)
  - Location: [backend_v2/services/learning_service.py](backend_v2/services/learning_service.py#L848-L878)
  - Code removed: projection no longer synthesizes human-readable `factors` strings or empty narrative placeholders. It now expects `factors`, `summary`, and `currentRecommendation` to be provided by the ExplainabilityEngine/LearningManager.
  - Why: narrative generation is out of projection scope.
  - Owner: `ExplainabilityEngine` / `LearningManager` (Layer 16 / 14).

Recommendations (actionable)
- Immediate: Move all metric derivations and scoring (accuracy percent conversion, win-rate scaling, learning progress calculation, ECE, calibration error, fallback selection logic) into their respective authoritative runtime owners.
- Short-term: Keep pure DTO assembly, light formatting (ISO timestamps) and safe type conversions inside the projection. Avoid deriving or manufacturing business metrics.
- Follow-up: Add a small documentation header to `learning_service.py` (or its docstring) enforcing 'no calculations' and linking to the owning runtime components.

Conclusion
- `learning_service.py` is mostly a projection, but it currently performs multiple non-trivial business calculations that must be moved upstream before final certification. See the Field Ownership Audit for mapping of each exported field to an owner.
