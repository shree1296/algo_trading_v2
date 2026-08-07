# TODO: Layer5 Scanner warm-up guard fix

## Root cause
- Layer 5 scanner's warm-up guard skips all events because state_store never
  reaches READY (only seeded by raw TICK_UPDATE_EVENT via process_tick, but the
  live pipeline is driven by OPTION_CHAIN_UPDATED_EVENT which never updated
  state_store).
- DB path pointed to legacy `archive/backend_legacy/storage/predictions.db`.

## Plan
- [x] Fix feature_store.py DB_PATH -> backend_v2/storage/predictions.db
- [x] Fix feature_service.process_chain() to seed state_store with real chain
      spot/oi/volume from OPTION_CHAIN_UPDATED_EVENT so READY is reached naturally
- [x] Update diag_feature_state.py DB path
- [x] Extend production_pipeline_validator.py to validate backend_v2 DB path +
      Layer4->5 READY state
- [ ] Restart backend and verify scanner events_received > 0 and candidates populate
