# Governance Validation Report

- **ERROR/CRITICAL:** 0
- **WARNING:** 49
- **INFO:** 48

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
| INFO | REFERENCE_RESOLUTION | External reference 'EXPLAIN.SCAN.001' (owned by a later phase) | decision_registry |
| INFO | REFERENCE_RESOLUTION | External reference 'EXPLAIN.PROBABILITY.001' (owned by a later phase) | decision_registry |
| INFO | REFERENCE_RESOLUTION | External reference 'EXPLAIN.BRAIN.001' (owned by a later phase) | decision_registry |
| INFO | REFERENCE_RESOLUTION | External reference 'EXPLAIN.RISK.001' (owned by a later phase) | decision_registry |
| INFO | REFERENCE_RESOLUTION | External reference 'EXPLAIN.CAPITAL.001' (owned by a later phase) | decision_registry |
| INFO | REFERENCE_RESOLUTION | External reference 'EXPLAIN.EXECUTION.001' (owned by a later phase) | decision_registry |
| INFO | REFERENCE_RESOLUTION | All namespaced references resolve |  |
| INFO | OWNERSHIP | Ownership matrix valid: single writer per field |  |
| INFO | FORMULA_UNIQUE | No duplicate formulas; formula graph acyclic |  |
| INFO | EVENT_SCHEMA | Event schema registry validated |  |
| INFO | DECISION | Decision registry validated |  |
| INFO | PROJECTION | Projection registry validated |  |
| INFO | API_CONTRACT | API contract registry validated |  |
| INFO | ENGINE_CONTRACT | Engine contract registry validated |  |
| INFO | DEPENDENCY_ACYCLIC | Dependency graph is acyclic and all references resolve |  |
| INFO | DRIFT | Drift detection is a Phase 5 concern. Stub active in Phase 0 — no runtime code is inspected. |  |
| INFO | DASHBOARD_IMMUTABILITY | Dashboard artifacts are pure governance derivations; no runtime coupling |  |
