# PHASE 2 ARCHITECTURAL FIX — TRACKER

**Goal:** Fix propagation + architecture without adding new features.
**Current stage:** ~78–82% → Target after all: 96–98%

## Priority 1 (Must Fix — propagation blockers)
- [ ] 1. `feature_engine.py` — publish dedicated `feature_metadata` (feature_state, history_status, feature_available, availability)
- [ ] 2. `feature_engine.py` — fix availability map: add `market_structure`/`max_pain` key so `MAX_PAIN_DISTANCE` normalizes
- [ ] 3. `feature_engine.py` — correct normalization (momentum from `price_acceleration`, not `price_change_pct`; gamma from real gamma)
- [ ] 4. `scanner_manager.py` — consume `feature_metadata` instead of contract metadata
- [ ] 5. `scanner_manager.py` — fix warm-up gate with explicit `None` handling
- [ ] 6. `feature_service.py` — ensure FEATURE_VECTOR_UPDATED_EVENT carries `features`, `normalized_features`, `feature_metadata`, `underlying_metadata`, scanner metadata separately

## Priority 2 (Quality — chain-level + shared contract)
- [ ] 7. Chain-level aggregation: PCR, Max Pain, Magnet, Gamma Exposure, OI Imbalance computed once per chain, attached to every CE/PE
- [ ] 8. Single normalized feature contract shared by Scanner / Probability / Confidence / Brain Score
- [ ] 9. Replace placeholder gamma proxy with real gamma
- [ ] 10. Normalize momentum using actual rolling acceleration values

## Priority 3 (Optimization)
- [ ] 11. Compute technical indicators once per option chain
- [ ] 12. Optional `deque(maxlen=...)` for history
- [ ] 13. Remove dead mappings and duplicated calculations

## Verification
- [ ] Integration test: FEATURE_VECTOR → SCANNER_CANDIDATE → PROBABILITY → SIGNAL round-trip (READY state)
- [ ] Warm-up test: no fake scores propagate during INITIALIZING/WARMING_UP
