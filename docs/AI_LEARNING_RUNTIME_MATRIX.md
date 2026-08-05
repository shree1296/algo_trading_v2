# AI Learning Runtime Ownership Matrix

This matrix maps the authoritative runtime event publishers to their owners, the `LearningService` subscription, projection methods, REST endpoints, frontend hooks, and widgets.

| Event | Publisher (file) | Runtime Owner | LearningService Subscriber | Projection Method(s) | Debug/REST Endpoint | Frontend Hook | Widget |
|---|---|---|---|---|---|---|---|
| ANALYTICS_UPDATED_EVENT | backend_v2/layer11_analytics/analytics_manager.py | AnalyticsManager / AccuracyEngine / PerformanceEngine | `learning_service` (learning_service.py) | `get_model_accuracy`, `get_confidence_calibration`, `get_summary`, `get_insights` | `/debug/learning-runtime`, frontend API routes | `useLearningAnalytics()` | AI Learning KPI bar, Accuracy chart |
| PATTERN_LIBRARY_UPDATED_EVENT | backend_v2/layer12_patterns/pattern_manager.py | PatternManager / PatternLibrary | `learning_service` | `get_pattern_library`, `get_pattern_discovery`, `get_promotion_queue` | `/debug/learning-runtime`, frontend API routes | `usePatternLibrary()` | Pattern library list, Promotion queue |
| PATTERN_DISCOVERED_EVENT | backend_v2/layer12_patterns/pattern_manager.py` (discovery modules) | PatternDiscovery | `learning_service` | `get_pattern_discovery`, `get_pattern_library` | `/debug/learning-runtime` | `useDiscoveredPatterns()` | Discovery timeline, Insights |
| LEARNING_PROGRESS_EVENT | backend_v2/layer14_learning/learning_manager.py | LearningManager | `learning_service` | `get_learning_queue`, `get_summary` | `/debug/learning-runtime` | `useLearningQueue()` | Learning queue widget |
| LEARNING_QUALITY_EVENT | backend_v2/layer14_learning/learning_manager.py | LearningManager / QualityOptimizer | `learning_service` | `get_insights`, `get_confidence_calibration` | `/debug/learning-runtime` | `useLearningQuality()` | Quality indicators |
| MODEL_UPDATED_EVENT | backend_v2/layer14_learning/learning_manager.py | ModelVersionManager | `learning_service` | `get_summary`, `get_timeline`, `get_insights` | `/debug/learning-runtime` | `useModelVersion()` | Model version badge, Timeline |
| OUTCOME_RESOLVED_EVENT | backend_v2/layer10_outcomes/outcome_manager.py | OutcomeManager / PredictionLifecycleManager | Indirect (AnalyticsManager publishes ANALYTICS_UPDATED_EVENT); LearningService may subscribe indirectly via analytics | Influences `get_summary`, `get_insights` via analytics | `/debug/learning-runtime` | `useOutcomes()` | Outcome-driven accuracy updates |

Notes and findings:
- The authoritative publisher for each primary learning metric is intended to be unique; the codebase contains a single primary publisher per event type (see `layer11_analytics`, `layer12_patterns`, `layer14_learning`, `layer10_outcomes`).
- Some runtime owners publish derived events (AnalyticsManager publishes `ANALYTICS_UPDATED_EVENT` after consuming `OUTCOME_RESOLVED_EVENT`). The traceability audit `backend_v2/tools/production_traceability_audit.md` already documents several such flows and identified a few gaps (e.g., PatternRuntime not subscribing to outcome events).
- `learning_service.py` is strictly a projection layer: snapshot caching and DTO projection. Any remaining business logic should live in the identified runtime owners.

Recommended next steps (short):
- Confirm frontend hooks (`use*` names above) against the React codebase; replace placeholders with actual hook names.
- Add automated checks to validate one-authoritative-publisher per event (could be a lint/test that scans for `publish_sync` calls).

Generated on: 2026-08-03
