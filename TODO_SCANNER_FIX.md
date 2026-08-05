# Scanner Leaderboard Fix + Production Pipeline Certification

## Root Causes Found
1. **Bug 1 (Primary)**: Scanner derived scores (`momentum_score`, `oi_score`, `greeks_score`, etc.) are stored nested under `vector["derived_scores"]`, but Layer 5 scanners read them at top-level → always 0 → all candidates filtered → only shadow candidates → empty leaderboard.
2. **Bug 2 (Secondary)**: Option symbol resolves to `UNKNOWN` because `_get_option_contract` never populates `tradingsymbol` from flattened `ce_*`/`pe_*` fields.

## Steps
- [ ] Fix 1: Flatten derived scores to top-level in `feature_engine.py build_feature_vector`
- [ ] Fix 2: Populate `tradingsymbol` in `feature_service.py _get_option_contract`
- [ ] Fix 3 (defensive): Make scanners read derived_scores fallback in `scanner_registry.py`
- [ ] Verify with `debug_full_pipeline.py` that non-shadow candidates are produced
- [ ] Extend `production_pipeline_validator.py` to certify full pipeline (Layers 0-22)
- [ ] Run production validator against live application
- [ ] Iterate until no blockers remain
