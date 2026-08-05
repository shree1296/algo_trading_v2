# Trading Cockpit Fix — Implementation Todo

## Root Cause
Layer 5 scanner's warm-up guard skips all events because `state_store` never reaches READY
(it's only seeded by TICK_UPDATE_EVENT via process_tick, but the live pipeline is driven by
OPTION_CHAIN_UPDATED_EVENT which never updates state_store). Additionally, `feature_store.py`
DB_PATH points to a legacy `archive/backend_legacy/storage/predictions.db` which violates the
requirement that all storage live under `backend_v2`.

## Steps
- [ ] Fix 1: `feature_store.py` DB_PATH → `backend_v2/storage/predictions.db`
- [ ] Fix 2: `feature_service.process_chain()` seed state_store with chain spot/oi/volume so READY is reached
- [ ] Fix 3: `diag_feature_state.py` DB path → backend_v2
- [ ] Fix 4: `production_pipeline_validator.py` validate backend_v2 DB path + Layer4→5 READY state
- [ ] Fix 5: Create verify script to confirm state_store READY + scanner events_received > 0
- [ ] Restart backend and run validator
- [ ] Verify Trading Cockpit populated
