# AI Learning Page Backend Wiring — Implementation TODO

## Step 1: Create `backend_v2/services/learning_service.py`
- [ ] EventBus projection read-model (following OpportunitiesService pattern)
- [ ] Subscribe to: ANALYTICS_UPDATED_EVENT, PATTERN_LIBRARY_UPDATED_EVENT, PATTERN_DISCOVERED_EVENT, LEARNING_PROGRESS_EVENT, LEARNING_QUALITY_EVENT, MODEL_UPDATED_EVENT, OUTCOME_RESOLVED_EVENT
- [ ] Expose: get_summary(), get_pattern_discovery(), get_learning_queue(), get_promotion_queue(), get_model_accuracy(), get_confidence_calibration(), get_feature_importance(), get_pattern_library(), get_insights(), get_timeline()
- [ ] Zero fallback policy — return {"status": "unavailable"} when data missing
- [ ] No calculations, no fabrication, no business logic

## Step 2: Create `backend_v2/api/learning_mapper.py`
- [ ] snake_case → camelCase mapper for all 10 response types
- [ ] No business logic, no calculations, no formatting

## Step 3: Rewrite `backend_v2/api/learning_router.py`
- [ ] Wire to LearningService via DI
- [ ] Remove ALL hardcoded values
- [ ] Remove ALL sample/fallback data
- [ ] Remove ALL placeholder narratives
- [ ] Remove `import random`
- [ ] Apply ZERO FALLBACK POLICY
- [ ] Thin delegate — no calculations, no aggregation, no filtering, no sorting

## Step 4: Register in `backend_v2/core/application.py`
- [ ] Import `learning_service`
- [ ] Register in ServiceRegistry
- [ ] Start in lifespan (before yield)
- [ ] Stop in finally block

## Step 5: Generate `AI_LEARNING_BACKEND_WIRING_REPORT.md`
- [ ] Executive Summary
- [ ] Seven Workstreams
- [ ] File-by-File Change Log
- [ ] Widget Ownership Matrix
- [ ] Field Ownership Matrix
- [ ] EventBus Ownership Matrix
- [ ] Runtime Ownership Matrix
- [ ] Projection Ownership Matrix
- [ ] API Ownership Matrix
- [ ] Repository Ownership Matrix
- [ ] Learning Lineage Matrix
- [ ] Frontend ↔ Backend Alignment Matrix
- [ ] Remaining Production Gaps
- [ ] Per-Widget Production Readiness Score
- [ ] Overall AI Learning Production Readiness Score
