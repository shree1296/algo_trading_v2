# Phase 2 (Stages 3-6) Implementation Tracker

## Stage 3 — Chain-Level Aggregation
- [x] Implement ChainAggregator (chain_aggregate.py)
- [x] Compute chain aggregate once per chain in feature_service.build_feature_vectors
- [x] Consume chain aggregate in feature_engine (no per-contract recompute)
- [x] Expose chain_aggregate in emitted feature vector (with version/timestamp/completeness/availability/confidence)
- [ ] Create scripts/benchmark_pipeline.py

## Layer 4 Derived Scores
- [ ] Add compute_derived_scores() to feature_engine producing authoritative derived_scores object
- [ ] Include derived_scores in feature vector & propagate through feature_service payload

## Stage 4 — Layer 5 Scanner Refactor
- [x] Expand scanner scoring formulas to consume full feature contract
- [x] Decouple scanner_enhancer.py from private FeatureEngine internals
- [ ] Add features_used metadata per scanner in scanner_registry.py
- [ ] Add scanner explainability diagnostics in scanner_manager.py (evidence, score_contribution, confidence_contribution, ranking_explanation, rejection_reason)

## Stage 5 — Layer 6 Refactor (Evidence Fusion Only)
- [ ] Refactor BrainScoreEngine to consume derived_scores (remove _score_regime/_score_patterns/_score_greeks/etc.)
- [ ] Propagate feature_contract reference through payload

## Stage 6 — End-to-End Validation & Reports
- [ ] Create scripts/validate_pipeline_states.py
- [ ] Create scripts/generate_feature_coverage_report.py
- [ ] Create scripts/generate_feature_contract_report.py
- [ ] Create docs/PHASE2_STAGE3_6_COMPLETION_REPORT.md
- [ ] Run all validation scripts successfully

## Cleanup
- [ ] Remove dead/duplicate scoring logic
- [ ] Centralize magic constants
