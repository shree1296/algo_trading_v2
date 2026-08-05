# Live Scanner Leaderboard UI Fix — Progress Tracker

## Root Cause
The live backend on port 8000 (PID 1904) was started BEFORE the scanner_registry.py /
scanner_manager.py / feature_engine.py fixes and is running STALE code. It reports
`scanned_count: 0` and produces no candidates, so no SCANNER_CANDIDATE_EVENT with
`brain_score` reaches the frontend → leaderboard shows "No candidates found".

## Steps
- [x] Investigate full live pipeline (frontend + backend)
- [x] Confirm fixed code produces candidates (debug_full_pipeline2.py → 348 candidates)
- [x] Create restart_backend.py
- [ ] Restart backend to load fixed code
- [ ] Verify live scanner status (scanned_count > 0, candidates present)
- [ ] Verify WebSocket emits SCANNER_CANDIDATE_EVENT with brain_score/ltp/oi/strength
- [ ] Confirm frontend leaderboard renders candidates
