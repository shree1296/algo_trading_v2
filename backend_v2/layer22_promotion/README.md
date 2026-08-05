Layer 22 — Production Promotion

This folder contains an offline-only promotion layer that validates and promotes approved research models into the local production model registry.

Components:
- `PromotionEngine` — final decision maker
- `PromotionManager` — orchestrates promotion flow and persistence
- `PromotionRuntime` — subscribes to `RESEARCH_COMPLETED_EVENT`
- `PromotionValidator` — metadata, checksum, compatibility and benchmark checks
- `CanaryEvaluator` — local historical replay
- `ProductionRepository` — in-memory, thread-safe storage for production artifacts

Behavior:
- Offline-only: no training, no inference, no trading, no remote deployment
- Publishes only `MODEL_PROMOTED_EVENT` and `MODEL_ROLLBACK_EVENT`
