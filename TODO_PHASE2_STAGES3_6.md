# PHASE 2 — Stages 3–6 Implementation Tracker

**Objective:** Make Layer 4 the single authoritative feature producer; eliminate duplicate feature engineering; make Layer 5 consume the full contract; make Layer 6 evidence-fusion only; validate end-to-end.

## Stage 3 — Chain-Level Aggregation
- [x] Implement ChainAggregator (chain_aggregate.py) computing all chain-level features once
- [x] Compute chain aggregate once per chain in feature_service.build_feature_vectors
- [x] Consume chain aggregate in feature_engine (no per-contract recompute)
- [ ] Expose chain_aggregate in the emitted feature vector / contract
- [ ] Add benchmark script (scripts/benchmark_pipeline.py) that measures chain aggregation time

## Stage 4 — Layer 5 Scanner Refactor
- [x] Expand scanner scoring formulas to consume full feature contract (scanner_registry.py)
- [x] Decouple scanner_enhancer.py from private FeatureEngine internals
- [ ] Add FEATURES_USED metadata + scanner diagnostics per scanner
- [ ] Add explainability diagnostics (evidence, confidence_contribution, score_contribution, ranking_explanation, rejection_reason) in scanner_manager.py

## Stage 5 — Layer 6 Refactor (Evidence Fusion Only)
- [x] Add authoritative derived sub-scores to Layer 4 (compute_derived_scores)
- [x] Refactor scoring_engine.py to consume Layer 4 sub-scores
- [x] Refactor confidence_engine.py to consume Layer 4 sub-scores
- [ ] Refactor brain_score_engine.py to consume regime_score & pattern_score directly (remove re-derivation)
- [ ] Propagate feature_contract reference through payload

## Stage 6 — End-to-End Validation & Cleanup
- [ ] Static validation (syntax, imports, architecture, propagation)
- [ ] Live validation (INITIALIZING/WARMING_UP/READY)
- [ ] scripts/generate_feature_coverage_report.py
- [ ] scripts/generate_feature_contract_report.py
- [ ] scripts/benchmark_pipeline.py
- [ ] scripts/validate_pipeline_states.py
- [ ] Generate docs/PHASE2_STAGE3_6_COMPLETION_REPORT.md with all deliverables

## Deliverables
- [ ] File Change Report
- [ ] Architecture Before/After
- [ ] Feature Contract
- [ ] Feature Usage Matrix
- [ ] Feature Coverage Report
- [ ] Performance Benchmark
- [ ] End-to-End Validation Report
- [ ] Feature Completeness Report
- [ ] Architecture Compliance Report
