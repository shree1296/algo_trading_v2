# decision_registry

- **Registry:** DECISION_REGISTRY
- **Version:** 1.1.0
- **Owner:** Decision/AI
- **Status:** ACTIVE
- **Schema_version:** 1

## Records

| id | decision | owner | explanation_ref | status | classification | inputs | outputs |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DECISION.SIGNAL.RAW | produce raw signal (BUY/SELL/NEUTRAL) and confirmed observability flag | ENG.BRAIN.AI | EXPLAIN.SIGNAL.001 | ACTIVE | RAW_SIGNAL | ["features", "probability"] | ["signal.action"] |
| DECISION.FINAL.DECISION | produce canonical final trading decision (decision_state) | ENG.CAPITAL | EXPLAIN.EV.001 | ACTIVE | FINAL_DECISION | ["expectedValue", "probability", "confidence"] | ["decision_state"] |
| DECISION.SCAN.PROMOTE | promote candidate to opportunity | ENG.SCANNER | EXPLAIN.SCAN.001 | ACTIVE |  | ["candidate"] | ["opportunity"] |
| DECISION.PROBABILITY.ACCEPT | accept candidate probability | ENG.PROBABILITY | EXPLAIN.PROBABILITY.001 | ACTIVE |  | ["features"] | ["probability"] |
| DECISION.BRAIN.APPROVE | approve opportunity with brain score | ENG.BRAIN.AI | EXPLAIN.BRAIN.001 | ACTIVE |  | ["probability", "features"] | ["brainScore"] |
| DECISION.RISK.APPROVE | approve opportunity for risk | ENG.RISK | EXPLAIN.RISK.001 | ACTIVE |  | ["brainScore"] | ["approved"] |
| DECISION.CAPITAL.ALLOCATE | allocate capital to approved opportunity | ENG.CAPITAL | EXPLAIN.CAPITAL.001 | ACTIVE |  | ["approved"] | ["capitalAllocated"] |
| DECISION.EXECUTE | execute order | ENG.EXECUTION | EXPLAIN.EXECUTION.001 | ACTIVE |  | ["capitalAllocated"] | ["order"] |
