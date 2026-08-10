# Governance Validation Report

- **ERROR/CRITICAL:** 0
- **WARNING:** 54
- **INFO:** 66

## Findings

| Severity | Rule | Message | Registry |
|----------|------|---------|----------|
| INFO | NO_RUNTIME_LEAK | No governance module imports a runtime module |  |
| WARNING | VERSION_LINEAGE | Entry ENG.MARKET.DATA carries a version but has no version_lineage | engine_contract_registry |
| WARNING | VERSION_LINEAGE | Entry ENG.MARKET.STATE carries a version but has no version_lineage | engine_contract_registry |
| WARNING | VERSION_LINEAGE | Entry ENG.FEATURE carries a version but has no version_lineage | engine_contract_registry |
| WARNING | VERSION_LINEAGE | Entry ENG.SCANNER carries a version but has no version_lineage | engine_contract_registry |
| WARNING | VERSION_LINEAGE | Entry ENG.PROBABILITY carries a version but has no version_lineage | engine_contract_registry |
| WARNING | VERSION_LINEAGE | Entry ENG.BRAIN.AI carries a version but has no version_lineage | engine_contract_registry |
| WARNING | VERSION_LINEAGE | Entry ENG.RISK carries a version but has no version_lineage | engine_contract_registry |
| WARNING | VERSION_LINEAGE | Entry ENG.EXECUTION carries a version but has no version_lineage | engine_contract_registry |
| WARNING | VERSION_LINEAGE | Entry ENG.OUTCOME carries a version but has no version_lineage | engine_contract_registry |
| WARNING | VERSION_LINEAGE | Entry ENG.ANALYTICS carries a version but has no version_lineage | engine_contract_registry |
| WARNING | VERSION_LINEAGE | Entry ENG.PATTERN carries a version but has no version_lineage | engine_contract_registry |
| WARNING | VERSION_LINEAGE | Entry ENG.LIBRARY carries a version but has no version_lineage | engine_contract_registry |
| WARNING | VERSION_LINEAGE | Entry ENG.LEARNING carries a version but has no version_lineage | engine_contract_registry |
| WARNING | VERSION_LINEAGE | Entry ENG.GOVERNANCE carries a version but has no version_lineage | engine_contract_registry |
| WARNING | VERSION_LINEAGE | Entry ENG.EXPLAINABILITY carries a version but has no version_lineage | engine_contract_registry |
| WARNING | VERSION_LINEAGE | Entry ENG.STRATEGY carries a version but has no version_lineage | engine_contract_registry |
| WARNING | VERSION_LINEAGE | Entry ENG.PORTFOLIO carries a version but has no version_lineage | engine_contract_registry |
| WARNING | VERSION_LINEAGE | Entry ENG.CAPITAL carries a version but has no version_lineage | engine_contract_registry |
| WARNING | VERSION_LINEAGE | Entry ENG.MEMORY carries a version but has no version_lineage | engine_contract_registry |
| WARNING | VERSION_LINEAGE | Entry ENG.PROMOTION carries a version but has no version_lineage | engine_contract_registry |
| WARNING | VERSION_LINEAGE | Entry ENG.MONITORING carries a version but has no version_lineage | engine_contract_registry |
| WARNING | VERSION_LINEAGE | Entry ENG.META.AI carries a version but has no version_lineage | engine_contract_registry |
| WARNING | VERSION_LINEAGE | Entry FORMULA.BRAIN.SCORE carries a version but has no version_lineage | formula_dependency_graph |
| WARNING | VERSION_LINEAGE | Entry FORMULA.PROBABILITY.CONFIDENCE carries a version but has no version_lineage | formula_dependency_graph |
| WARNING | VERSION_LINEAGE | Entry FORMULA.PROBABILITY.EV carries a version but has no version_lineage | formula_dependency_graph |
| WARNING | VERSION_LINEAGE | Entry FORMULA.STRATEGY.COMPOSITE carries a version but has no version_lineage | formula_dependency_graph |
| WARNING | VERSION_LINEAGE | Entry FORMULA.STRATEGY.BREADTH carries a version but has no version_lineage | formula_dependency_graph |
| WARNING | VERSION_LINEAGE | Entry FORMULA.CAPITAL.KELLY carries a version but has no version_lineage | formula_dependency_graph |
| WARNING | VERSION_LINEAGE | Entry FORMULA.CAPITAL.RISKBUDGET carries a version but has no version_lineage | formula_dependency_graph |
| WARNING | VERSION_LINEAGE | Entry FORMULA.RISK.POSITIONSIZE carries a version but has no version_lineage | formula_dependency_graph |
| WARNING | VERSION_LINEAGE | Entry FORMULA.ANALYTICS.ACCURACY carries a version but has no version_lineage | formula_dependency_graph |
| WARNING | VERSION_LINEAGE | Entry FORMULA.ANALYTICS.PRECISION carries a version but has no version_lineage | formula_dependency_graph |
| WARNING | VERSION_LINEAGE | Entry FORMULA.ANALYTICS.RECALL carries a version but has no version_lineage | formula_dependency_graph |
| WARNING | VERSION_LINEAGE | Entry FORMULA.ANALYTICS.F1 carries a version but has no version_lineage | formula_dependency_graph |
| WARNING | VERSION_LINEAGE | Entry FORMULA.CALIBRATION.ECE carries a version but has no version_lineage | formula_dependency_graph |
| WARNING | VERSION_LINEAGE | Entry FORMULA.FEATURE.MOMENTUM carries a version but has no version_lineage | formula_dependency_graph |
| WARNING | VERSION_LINEAGE | Entry FORMULA.FEATURE.OI carries a version but has no version_lineage | formula_dependency_graph |
| WARNING | VERSION_LINEAGE | Entry FORMULA.FEATURE.GREEKS carries a version but has no version_lineage | formula_dependency_graph |
| WARNING | VERSION_LINEAGE | Entry FORMULA.FEATURE.VOLATILITY carries a version but has no version_lineage | formula_dependency_graph |
| WARNING | VERSION_LINEAGE | Entry FORMULA.FEATURE.PCR carries a version but has no version_lineage | formula_dependency_graph |
| WARNING | VERSION_LINEAGE | Entry FORMULA.FEATURE.STRUCTURE carries a version but has no version_lineage | formula_dependency_graph |
| WARNING | VERSION_LINEAGE | Entry FORMULA.EXECUTION.SLIPPAGE carries a version but has no version_lineage | formula_dependency_graph |
| WARNING | VERSION_LINEAGE | Entry PROJECTION.DASHBOARD carries a version but has no version_lineage | projection_registry |
| WARNING | VERSION_LINEAGE | Entry PROJECTION.MARKET_INTELLIGENCE carries a version but has no version_lineage | projection_registry |
| WARNING | VERSION_LINEAGE | Entry PROJECTION.LEARNING carries a version but has no version_lineage | projection_registry |
| WARNING | VERSION_LINEAGE | Entry API.DASHBOARD.GET carries a version but has no version_lineage | api_contract_registry |
| WARNING | VERSION_LINEAGE | Entry API.OPPORTUNITIES.GET carries a version but has no version_lineage | api_contract_registry |
| WARNING | VERSION_LINEAGE | Entry API.HEALTH.GET carries a version but has no version_lineage | api_contract_registry |
| WARNING | VERSION_LINEAGE | Entry API.LEARNING.GET carries a version but has no version_lineage | api_contract_registry |
| INFO | VERSION_LINEAGE | Version lineages and dependency version ranges valid |  |
| INFO | ID_UNIQUENESS | Derived registry state_ownership_matrix reuses source ID 'FIELD.OPPORTUNITY.BRAIN.SCORE' (allowed) | state_ownership_matrix |
| INFO | ID_UNIQUENESS | Derived registry state_ownership_matrix reuses source ID 'FIELD.OPPORTUNITY.PROBABILITY' (allowed) | state_ownership_matrix |
| INFO | ID_UNIQUENESS | Derived registry state_ownership_matrix reuses source ID 'FIELD.OPPORTUNITY.CONFIDENCE' (allowed) | state_ownership_matrix |
| INFO | ID_UNIQUENESS | Derived registry state_ownership_matrix reuses source ID 'FIELD.OPPORTUNITY.EXPECTED.VALUE' (allowed) | state_ownership_matrix |
| INFO | ID_UNIQUENESS | Derived registry state_ownership_matrix reuses source ID 'FIELD.OPPORTUNITY.CAPITAL.REQUIRED' (allowed) | state_ownership_matrix |
| INFO | ID_UNIQUENESS | Derived registry state_ownership_matrix reuses source ID 'FIELD.OPPORTUNITY.QTY' (allowed) | state_ownership_matrix |
| INFO | ID_UNIQUENESS | Derived registry state_ownership_matrix reuses source ID 'FIELD.OPPORTUNITY.STATUS' (allowed) | state_ownership_matrix |
| INFO | ID_UNIQUENESS | Derived registry state_ownership_matrix reuses source ID 'FIELD.OPPORTUNITY.RANK' (allowed) | state_ownership_matrix |
| INFO | ID_UNIQUENESS | Derived registry state_ownership_matrix reuses source ID 'FIELD.OPPORTUNITY.RANK.DELTA' (allowed) | state_ownership_matrix |
| INFO | ID_UNIQUENESS | Derived registry state_ownership_matrix reuses source ID 'FIELD.DECISION.STATE' (allowed) | state_ownership_matrix |
| INFO | ID_UNIQUENESS | Derived registry state_ownership_matrix reuses source ID 'FIELD.DECISION.TRACE' (allowed) | state_ownership_matrix |
| INFO | ID_UNIQUENESS | Derived registry state_ownership_matrix reuses source ID 'FIELD.RISK.POSITION.SIZE' (allowed) | state_ownership_matrix |
| INFO | ID_UNIQUENESS | Derived registry state_ownership_matrix reuses source ID 'FIELD.RISK.STOP.LOSS' (allowed) | state_ownership_matrix |
| INFO | ID_UNIQUENESS | Derived registry state_ownership_matrix reuses source ID 'FIELD.RISK.TARGET.1' (allowed) | state_ownership_matrix |
| INFO | ID_UNIQUENESS | Derived registry state_ownership_matrix reuses source ID 'FIELD.RISK.TARGET.2' (allowed) | state_ownership_matrix |
| INFO | ID_UNIQUENESS | Derived registry state_ownership_matrix reuses source ID 'FIELD.CAPITAL.ALLOCATED' (allowed) | state_ownership_matrix |
| INFO | ID_UNIQUENESS | Derived registry state_ownership_matrix reuses source ID 'FIELD.CAPITAL.RESERVED' (allowed) | state_ownership_matrix |
| INFO | ID_UNIQUENESS | Derived registry state_ownership_matrix reuses source ID 'FIELD.CAPITAL.RISK.BUDGET' (allowed) | state_ownership_matrix |
| INFO | ID_UNIQUENESS | Derived registry state_ownership_matrix reuses source ID 'FIELD.EXECUTION.FILL.PRICE' (allowed) | state_ownership_matrix |
| INFO | ID_UNIQUENESS | Derived registry state_ownership_matrix reuses source ID 'FIELD.ANALYTICS.OVERALL.ACCURACY' (allowed) | state_ownership_matrix |
| INFO | ID_UNIQUENESS | Derived registry state_ownership_matrix reuses source ID 'FIELD.MARKET.REGIME' (allowed) | state_ownership_matrix |
| INFO | ID_UNIQUENESS | Derived registry state_ownership_matrix reuses source ID 'FIELD.MARKET.COMPOSITE' (allowed) | state_ownership_matrix |
| INFO | ID_UNIQUENESS | Derived registry state_ownership_matrix reuses source ID 'FIELD.MARKET.BREADTH' (allowed) | state_ownership_matrix |
| INFO | ID_UNIQUENESS | Derived registry engine_runtime_spec reuses source ID 'ENG.MARKET.DATA' (allowed) | engine_runtime_spec |
| INFO | ID_UNIQUENESS | Derived registry engine_runtime_spec reuses source ID 'ENG.FEATURE' (allowed) | engine_runtime_spec |
| INFO | ID_UNIQUENESS | Derived registry engine_runtime_spec reuses source ID 'ENG.SCANNER' (allowed) | engine_runtime_spec |
| INFO | ID_UNIQUENESS | Derived registry engine_runtime_spec reuses source ID 'ENG.CAPITAL' (allowed) | engine_runtime_spec |
| INFO | ID_UNIQUENESS | Derived registry engine_runtime_spec reuses source ID 'ENG.EXECUTION' (allowed) | engine_runtime_spec |
| INFO | ID_UNIQUENESS | Derived registry failure_recovery reuses source ID 'ENG.MARKET.DATA' (allowed) | failure_recovery |
| INFO | ID_UNIQUENESS | Derived registry failure_recovery reuses source ID 'ENG.EXECUTION' (allowed) | failure_recovery |
| INFO | ID_UNIQUENESS | Derived registry failure_recovery reuses source ID 'ENG.CAPITAL' (allowed) | failure_recovery |
| INFO | REFERENCE_RESOLUTION | External reference 'EXPLAIN.SIGNAL.001' (owned by a later phase) | decision_registry |
| INFO | REFERENCE_RESOLUTION | External reference 'EXPLAIN.EV.001' (owned by a later phase) | decision_registry |
| INFO | REFERENCE_RESOLUTION | External reference 'EXPLAIN.SCAN.001' (owned by a later phase) | decision_registry |
| INFO | REFERENCE_RESOLUTION | External reference 'EXPLAIN.PROBABILITY.001' (owned by a later phase) | decision_registry |
| INFO | REFERENCE_RESOLUTION | External reference 'EXPLAIN.BRAIN.001' (owned by a later phase) | decision_registry |
| INFO | REFERENCE_RESOLUTION | External reference 'EXPLAIN.RISK.001' (owned by a later phase) | decision_registry |
| INFO | REFERENCE_RESOLUTION | External reference 'EXPLAIN.CAPITAL.001' (owned by a later phase) | decision_registry |
| INFO | REFERENCE_RESOLUTION | External reference 'EXPLAIN.EXECUTION.001' (owned by a later phase) | decision_registry |
| INFO | REFERENCE_RESOLUTION | All namespaced references resolve |  |
| INFO | OWNERSHIP | Ownership matrix valid: single writer per field |  |
| INFO | EV-002 | Canonical EV owner intact: backend_v2/layer19_capital/ev_engine.py::EVEngine.compute_ev |  |
| WARNING | EV-003 | Possible duplicate EV computation outside canonical owner: backend_v2\layer19_capital\capital_competition.py (1 pattern hit(s)). Verify before deleting — may be a legitimate consumer. |  |
| WARNING | EV-003 | Possible duplicate EV computation outside canonical owner: backend_v2\tests\test_phase2b_decision_trace.py (7 pattern hit(s)). Verify before deleting — may be a legitimate consumer. |  |
| WARNING | EV-003 | Possible duplicate EV computation outside canonical owner: backend_v2\tests\test_phase2c_b1_full_chain.py (13 pattern hit(s)). Verify before deleting — may be a legitimate consumer. |  |
| WARNING | EV-003 | Possible duplicate EV computation outside canonical owner: backend_v2\tests\test_phase2c_decisiontrace_live_join.py (10 pattern hit(s)). Verify before deleting — may be a legitimate consumer. |  |
| INFO | CAP-002 | Canonical Layer 19 PositionSizer.size intact (qty/positionSize owner): backend_v2/layer19_capital/position_sizer.py |  |
| INFO | CAP-002 | Field naming gap: governance declares capitalRequired but no Layer 19 file uses that exact token (capital/capital_percent/capital_deployed used instead). Non-blocking; ownership intact. |  |
| INFO | CAP-003 | Legacy capital reference retained in deprecated module (backend_v2\layer19_capital\capital_orchestrator.py) — allowed for back-compat documentation. Layer 19 remains SOLE capital owner. |  |
| INFO | CAP-003 | CAP-003 OK — no live Layer 8 / legacy capital references found; Layer 19 is the SOLE capital owner. |  |
| INFO | CAP-005 | Layer 19 CapitalEngine is the single capital authority (backend_v2/layer19_capital/capital_engine.py); no competing live Layer 8 capital authority detected. |  |
| INFO | CAP-001 | Capital ownership is single-owner (ENG.CAPITAL): capitalRequired/qty/positionSize verified |  |
| INFO | DEC-001 | Canonical final-decision owner intact: backend_v2/layer19_capital/ev_engine.py::EVEngine._decide (decision_state producer) |  |
| INFO | DEC-002 | SignalEngine is RAW_SIGNAL-only (signal.action); it does not write decision_state. Final decision intact. |  |
| WARNING | DEC-003 | Possible duplicate decision_state writer outside canonical decision path: backend_v2\tests\test_phase2b_decision_trace.py. Verify whether it is a consumer/transformer/persist/display (legit) vs a recompute (duplicate). |  |
| INFO | DEC-004 | decision_registry declares the FINAL decision_state owner (ENG.CAPITAL) |  |
| INFO | TRACE-001 | DecisionTrace is a pure observation record (no EV/prob/capital/signal computation) |  |
| INFO | TRACE-002 | DecisionTrace is frozen (immutable) — field sources are upstream-owned references |  |
| INFO | TRACE-003 | DecisionTrace does not mutate decision_state (observation-only) |  |
| INFO | TRACE-004 | SignalEngine metadata carries a 'decision_trace' key as an observability/serialization label. It is NOT the canonical immutable DecisionTrace artifact (which is produced only by the EV Engine). Do not merge these concepts. |  |
| INFO | FORMULA_UNIQUE | No duplicate formulas; formula graph acyclic |  |
| INFO | EVENT_SCHEMA | Event schema registry validated |  |
| INFO | DECISION | Decision registry validated |  |
| INFO | PROJECTION | Projection registry validated |  |
| INFO | API_CONTRACT | API contract registry validated |  |
| INFO | ENGINE_CONTRACT | Engine contract registry validated |  |
| INFO | DEPENDENCY_ACYCLIC | Dependency graph is acyclic and all references resolve |  |
| INFO | DRIFT | Drift detection is a Phase 5 concern. Stub active in Phase 0 — no runtime code is inspected. |  |
| INFO | DASHBOARD_IMMUTABILITY | Dashboard artifacts are pure governance derivations; no runtime coupling |  |
