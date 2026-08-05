# PHASE 2 — FINAL FEATURE ENGINEERING COMPLETION (Staged Tracker)

**Target:** Institutional production standard — 95–98% feature completeness.
**Approach:** Staged batches, each validated before proceeding.

---

## Stage 1 — Propagation & Feature Contract ✅ COMPLETE
**Files:** `feature_engine.py`, `feature_service.py`, `feature_manager.py`, `scanner_manager.py`

- [x] Publish dedicated `feature_metadata` channel (feature_state, history_status, history_depth, history_ready, warmup_progress, feature_available, completeness_score, availability).
- [x] Keep `metadata` (contract) / `feature_metadata` / `underlying_metadata` independent.
- [x] Warm-up consumes `feature_metadata.feature_state`; explicit None handling; no silent READY default.
- [x] Preserve `_availability` through normalization (no longer popped before return).
- [x] Fix `_normalize_features`: PRICE_ACCELERATION reads `price_acceleration`; per-value None handling; no fake zeros.
- [x] Normalized values never overwrite valid raw values with None (scanner mapping skip).
- [x] Momentum returns None (not 0.0) during warm-up.
- [x] Validate FEATURE_VECTOR_UPDATED_EVENT → SCANNER_CANDIDATE_EVENT with READY. (code + static validation)
- [ ] Integration test passes (live pipeline) — pending live run.

## Stage 2 — Feature Correctness ✅ COMPLETE
**Files:** `feature_engine.py`, `feature_service.py`, `market_state_store.py`, `feature_contract.md`

- [x] OI-weighted flow magnitudes (not strike counts) + weak/moderate/strong/extreme classification (`*_entry`).
- [x] Momentum from rolling history everywhere; consistent normalization scale; returns None (never fake 0) with `momentum_availability`.
- [x] `max_pain_drift` = actual max-pain movement (from `max_pain_history`); `magnet_strength` computed in Layer 4.
- [x] Genuine gamma_k / gamma_proxy; `gamma_exposure_pct` normalized 0–1.
- [x] **Fixed gamma_proxy override bug**: `_compute_volatility_features` was overwriting genuine gamma_proxy with bollinger/0.0; now gamma_proxy carries genuine gamma-derived value (== gamma_exposure_pct).
- [x] `atm_concentration` implemented (raw/normalized/available).
- [x] Availability metadata for every feature (`feature_availability`).
- [x] Normalization metadata (`_normalization_metadata`).
- [x] Feature Contract Specification generated: `feature_contract.md`.
- [x] Validation + functional tests pass with READY state from 55+ bars.

## Stage 3 — Chain-Level Aggregation
**Files:** `feature_engine.py`, `market_state_store.py`

- [ ] Chain aggregates computed once (PCR, gamma exposure, OI imbalance, max pain, magnet, spread, market structure, IV/liquidity summary).
- [ ] Shared across all CE/PE contracts.
- [ ] Performance comparison.

## Stage 4 — Layer 5 Scanner Refactor
**Files:** `scanner_manager.py`, `scanner_registry.py`, `scanner_enhancer.py`

- [ ] Consume complete feature contract.
- [ ] Feature usage matrix + decision trace.

## Stage 5 — Layer 6 Refactor
**Files:** `scoring_engine.py`, `confidence_engine.py`, `probability_engine.py`, `brain_score_engine.py`

- [ ] Consume Layer 4 outputs; remove duplicate feature engineering.
- [ ] Evidence mapping + before/after comparison.

## Stage 6 — End-to-End Validation & Cleanup

- [ ] INITIALIZING blocks downstream.
- [ ] WARMING_UP blocks downstream.
- [ ] READY enables full pipeline.
- [ ] No feature silently dropped / overwritten with None.
- [ ] Performance regression benchmark.
- [ ] Feature completeness report (95–98%).

