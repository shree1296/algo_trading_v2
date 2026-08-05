# AI Learning Frontend ↔ Backend Contract Matrix

Summary: per-widget mapping from React component → frontend hook → API call → router endpoint → LearningService projection method → authoritative event source.

- LearningKPIBar
  - Component: frontend/src/ai_learning/components/KPIBar/LearningKPIBar.tsx
  - Hook: `useLearningSummary` (frontend/src/ai_learning/hooks/useLearningSummary.ts)
  - API: `getLearningSummary()` → GET `/api/v2/learning/summary`
  - Router: `backend_v2/api/learning_router.py` → `get_learning_summary()`
  - Projection: `backend_v2/services/learning_service.py` → `get_summary()`
  - Authoritative events: MODEL_UPDATED_EVENT, ANALYTICS_UPDATED_EVENT, PATTERN_LIBRARY_UPDATED_EVENT

- LearningQueuePanel
  - Component: frontend/src/ai_learning/components/LearningQueue/LearningQueuePanel.tsx
  - Hook: `useLearningQueue` (frontend/src/ai_learning/hooks/useLearningQueue.ts)
  - API: `getLearningQueue()` → GET `/api/v2/learning/learning-queue`
  - Router: `get_learning_queue()`
  - Projection: `LearningService.get_learning_queue()`
  - Authoritative events: LEARNING_PROGRESS_EVENT

- PromotionQueuePanel
  - Component: frontend/src/ai_learning/components/PromotionQueue/PromotionQueuePanel.tsx
  - Hook: `usePromotionQueue` (frontend/src/ai_learning/hooks/usePromotionQueue.ts)
  - API: `getPromotionQueue()` → GET `/api/v2/learning/promotion-queue`
  - Router: `get_promotion_queue()`
  - Projection: `LearningService.get_promotion_queue()`
  - Authoritative events: PATTERN_LIBRARY_UPDATED_EVENT (PromotionEngine → PatternLibrary)

- PatternLibraryPanel
  - Component: frontend/src/ai_learning/components/PatternLibrary/PatternLibraryPanel.tsx
  - Hook: `usePatternLibrary` (frontend/src/ai_learning/hooks/usePatternLibrary.ts)
  - API: `getPatternLibrary()` → GET `/api/v2/learning/pattern-library` (params: page, pageSize)
  - Router: `get_pattern_library()`
  - Projection: `LearningService.get_pattern_library()`
  - Authoritative events: PATTERN_LIBRARY_UPDATED_EVENT, PATTERN_DISCOVERED_EVENT

- PatternDiscoveryPanel
  - Component: frontend/src/ai_learning/components/PatternDiscovery/PatternDiscoveryPanel.tsx
  - Hook: `usePatternDiscovery` (frontend/src/ai_learning/hooks/usePatternDiscovery.ts)
  - API: `getPatternDiscovery()` → GET `/api/v2/learning/pattern-discovery`
  - Router: `get_pattern_discovery()`
  - Projection: `LearningService.get_pattern_discovery()`
  - Authoritative events: PATTERN_DISCOVERED_EVENT, PATTERN_LIBRARY_UPDATED_EVENT

- ModelAccuracyPanel
  - Component: frontend/src/ai_learning/components/ModelAccuracy/ModelAccuracyPanel.tsx
  - Hook: `useModelAccuracy` (frontend/src/ai_learning/hooks/useModelAccuracy.ts)
  - API: `getModelAccuracy()` → GET `/api/v2/learning/model-accuracy`
  - Router: `get_model_accuracy()`
  - Projection: `LearningService.get_model_accuracy()`
  - Authoritative events: ANALYTICS_UPDATED_EVENT

- ConfidenceCalibrationPanel
  - Component: frontend/src/ai_learning/components/ConfidenceCalibration/ConfidenceCalibrationPanel.tsx
  - Hook: `useConfidenceCalibration` (frontend/src/ai_learning/hooks/useConfidenceCalibration.ts)
  - API: `getConfidenceCalibration()` → GET `/api/v2/learning/confidence-calibration`
  - Router: `get_confidence_calibration()`
  - Projection: `LearningService.get_confidence_calibration()`
  - Authoritative events: ANALYTICS_UPDATED_EVENT (calibration buckets)

- FeatureImportancePanel
  - Component: frontend/src/ai_learning/components/FeatureImportance/FeatureImportancePanel.tsx
  - Hook: `useFeatureImportance` (frontend/src/ai_learning/hooks/useFeatureImportance.ts)
  - API: `getFeatureImportance()` → GET `/api/v2/learning/feature-importance`
  - Router: `get_feature_importance()`
  - Projection: `LearningService.get_feature_importance()`
  - Authoritative events: PATTERN_DISCOVERED_EVENT, PATTERN_LIBRARY_UPDATED_EVENT

- LearningInsightsPanel
  - Component: frontend/src/ai_learning/components/LearningInsights/LearningInsightsPanel.tsx
  - Hook: `useLearningInsights` (frontend/src/ai_learning/hooks/useLearningInsights.ts)
  - API: `getLearningInsights()` → GET `/api/v2/learning/insights`
  - Router: `get_learning_insights()`
  - Projection: `LearningService.get_insights()`
  - Authoritative events: MODEL_UPDATED_EVENT, ANALYTICS_UPDATED_EVENT, LEARNING_QUALITY_EVENT

- PatternLibrary (types)
  - Frontend types defined at frontend/src/ai_learning/types/* match mapper output keys (camelCase): see pattern_library.ts, learning.ts, accuracy.ts, calibration.ts, feature.ts, pattern.ts.

Findings
- End-to-end field names and DTO shapes are consistent: frontend types expect camelCase keys and backend_v2/api/learning_mapper.py produces matching camelCase DTOs.
- Router is mounted under prefix `/api/v2` (see backend_v2/core/application.py) so frontend API base `/api/v2/learning/*` aligns.
- The LearningService projection methods return `status: "unavailable"` in canonical zero-fallback cases; mapper passes through `status` for unavailable responses. Frontend hooks ignore extra `status` fields and consume expected metrics.

Next steps (suggested)
- Optionally run an automated contract test: call each `/api/v2/learning/*` endpoint against the running backend (or TestClient) and assert the JSON keys match frontend types.
- Produce a per-field ownership matrix (if you want per-field owner evidence).
