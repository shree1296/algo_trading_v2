# AI Learning — Field Ownership Audit

For each `/api/v2/learning/*` endpoint, this document maps every returned field to: Projection Method → Runtime Snapshot → Runtime Owner → Original Engine → EventBus Event.

1) `/api/v2/learning/summary` (projection: `LearningService.get_summary`)
- `modelVersion`
  - Projection Method: `get_summary()`
  - Runtime Snapshot: `self._model_update` (payload from MODEL_UPDATED_EVENT)
  - Runtime Owner: `ModelVersionManager` (Layer 14)
  - Original Engine: ModelVersionManager / LearningManager
  - EventBus Event: `MODEL_UPDATED_EVENT`

- `overallAccuracy`
  - Projection Method: `get_summary()`
  - Runtime Snapshot: `self._analytics` (`accuracy` subkey from ANALYTICS_UPDATED_EVENT)
  - Runtime Owner: `AccuracyEngine` (Layer 11)
  - Original Engine: AccuracyEngine
  - EventBus Event: `ANALYTICS_UPDATED_EVENT`

- `activePatterns`, `pendingPatterns`, `promotionQueue`
  - Projection Method: `get_summary()`
  - Runtime Snapshot: `self._pattern_library`, `self._pattern_discovery`
  - Runtime Owner: `PatternManager` (Layer 12/13)
  - Original Engine: PatternLibrary / PromotionEngine
  - EventBus Event: `PATTERN_LIBRARY_UPDATED_EVENT`, `PATTERN_DISCOVERED_EVENT`

- `learningQueue`
  - Projection Method: `get_summary()`
  - Runtime Snapshot: derived from `self._pattern_library` and `self._pattern_discovery`
  - Runtime Owner: `LearningManager` / `PatternManager` (see Purity Audit — derived here)
  - Original Engine: LearningManager / PatternLibrary
  - EventBus Event: `LEARNING_PROGRESS_EVENT` (preferred source) or `PATTERN_LIBRARY_UPDATED_EVENT`

- `confidenceScore`
  - Projection Method: `get_summary()`
  - Runtime Snapshot: `self._analytics` (`confidence` subkey)
  - Runtime Owner: `ConfidenceEngine` / AnalyticsManager (Layer 6/11)
  - Original Engine: ConfidenceEngine
  - EventBus Event: `ANALYTICS_UPDATED_EVENT`

- `todayImprovements`
  - Projection Method: `get_summary()`
  - Runtime Snapshot: `self._learning_progress` (`progress.today_improvements`)
  - Runtime Owner: `LearningManager` (Layer 14)
  - Original Engine: LearningManager
  - EventBus Event: `LEARNING_PROGRESS_EVENT`

2) `/api/v2/learning/pattern-discovery` (`get_pattern_discovery`)
- `patterns`, `totalCount`, `updatedAt`
  - Projection Method: `get_pattern_discovery()`
  - Runtime Snapshot: `self._pattern_discovery` or `self._pattern_library`
  - Runtime Owner: `PatternDiscovery` / `PatternManager` (Layer 12/13)
  - Original Engine: PatternDiscoveryEngine
  - EventBus Event: `PATTERN_DISCOVERED_EVENT`, `PATTERN_LIBRARY_UPDATED_EVENT`

3) `/api/v2/learning/learning-queue` (`get_learning_queue`)
- `queue` items: `pattern`, `currentConfidence`, `requiredSamples`, `collectedSamples`, `learningProgress`, `estimatedCompletion`, `currentStatus`
  - Projection Method: `get_learning_queue()`
  - Runtime Snapshot: `self._learning_progress` (progress.queue)
  - Runtime Owner: `LearningManager` (Layer 14)
  - Original Engine: LearningManager
  - EventBus Event: `LEARNING_PROGRESS_EVENT`

4) `/api/v2/learning/promotion-queue` (`get_promotion_queue`)
- `queue` items: `pattern`, `accuracy`, `confidence`, `winRate`, `profitFactor`, `risk`, `promotionStatus`, `approvalStatus`
  - Projection Method: `get_promotion_queue()`
  - Runtime Snapshot: `self._pattern_library` or `self._pattern_discovery`
  - Runtime Owner: `PromotionEngine` / `PatternManager` (Layer 22 / 13)
  - Original Engine: PromotionEngine
  - EventBus Event: `PATTERN_LIBRARY_UPDATED_EVENT` (Promotion annotations)

5) `/api/v2/learning/model-accuracy` (`get_model_accuracy`)
- fields: `overallAccuracy`, `accuracy7Day`, `accuracy30Day`, `bullAccuracy`, `bearAccuracy`, `neutralAccuracy`, `predictionAccuracy`, `executionAccuracy`, `accuracyTrend`, `rollingAccuracy`, `versionComparison`, `updatedAt`
  - Projection Method: `get_model_accuracy()`
  - Runtime Snapshot: `self._analytics` (accuracy/performance payload)
  - Runtime Owner: `AccuracyEngine` (Layer 11)
  - Original Engine: AccuracyEngine
  - EventBus Event: `ANALYTICS_UPDATED_EVENT`

6) `/api/v2/learning/confidence-calibration` (`get_confidence_calibration`)
- fields: `calibration`, `overallCalibrationError`, `overconfidenceBias`, `underconfidenceBias`, `updatedAt`
  - Projection Method: `get_confidence_calibration()`
  - Runtime Snapshot: `self._analytics.calibration` (buckets, ece)
  - Runtime Owner: `CalibrationEngine` / `AccuracyEngine` (Layer 11)
  - Original Engine: CalibrationEngine
  - EventBus Event: `ANALYTICS_UPDATED_EVENT`

7) `/api/v2/learning/feature-importance` (`get_feature_importance`)
- fields: `features`, `totalCount`, `updatedAt`
  - Projection Method: `get_feature_importance()`
  - Runtime Snapshot: `self._pattern_discovery` or `self._pattern_library` (feature_importance)
  - Runtime Owner: `FeatureImportance` (Layer 12)
  - Original Engine: FeatureImportanceEngine
  - EventBus Event: `PATTERN_DISCOVERED_EVENT`, `PATTERN_LIBRARY_UPDATED_EVENT`

8) `/api/v2/learning/pattern-library` (`get_pattern_library`)
- fields: `patterns`, `totalCount`, `page`, `pageSize`, `totalPages`, `updatedAt`
  - Projection Method: `get_pattern_library()`
  - Runtime Snapshot: `self._pattern_library`
  - Runtime Owner: `PatternManager` (Layer 13)
  - Original Engine: PatternLibrary
  - EventBus Event: `PATTERN_LIBRARY_UPDATED_EVENT`

9) `/api/v2/learning/insights` (`get_insights`)
- fields: `modelVersion`, `todayLearning`, `currentRecommendation`, `summary`, `confidence`, `factors`, `updatedAt`
  - Projection Method: `get_insights()`
  - Runtime Snapshot: `self._analytics`, `self._model_update`, `self._learning_quality`
  - Runtime Owner: `ExplainabilityEngine` / `LearningManager` / `ModelVersionManager` (Layer 16 / 14)
  - Original Engine: ExplainabilityEngine, LearningManager
  - EventBus Event: `MODEL_UPDATED_EVENT`, `ANALYTICS_UPDATED_EVENT`, `LEARNING_QUALITY_EVENT`

10) `/api/v2/learning/timeline` (`get_timeline`)
- fields: `events`, `totalCount`, `updatedAt`
  - Projection Method: `get_timeline()`
  - Runtime Snapshot: `self._model_update`, `self._pattern_library`
  - Runtime Owner: `ModelVersionManager` / `PatternManager`
  - Original Engine: ModelVersionManager, PatternManager
  - EventBus Event: `MODEL_UPDATED_EVENT`, `PATTERN_LIBRARY_UPDATED_EVENT`

Verification Notes
- Most fields have clear single authoritative owners (AccuracyEngine, LearningManager, PatternManager, etc.).
- Exceptions: `learningQueue` and `pending` are currently derived inside the projection; they should be published by `LearningManager` (single owner).

Action Items
- Update upstream runtimes to publish any derived/display-ready metrics (percent-scaled accuracy, learningProgress, promotion annotations) rather than computing them in `learning_service.py`.
- After upstream changes, remove derivation code from projection and keep only safe type conversions and timestamp formatting.
