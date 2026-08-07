# decision_registry

- **Registry:** DECISION_REGISTRY
- **Version:** 1.0.0
- **Owner:** Decision/AI
- **Status:** ACTIVE
- **Schema_version:** 1

## Records

| id | decision | owner | explanation_ref | status | inputs | outputs |
| --- | --- | --- | --- | --- | --- | --- |
| DECISION.SCAN.PROMOTE | promote candidate to opportunity | ENG.SCANNER | EXPLAIN.SCAN.001 | ACTIVE | ["candidate"] | ["opportunity"] |
| DECISION.PROBABILITY.ACCEPT | accept candidate probability | ENG.PROBABILITY | EXPLAIN.PROBABILITY.001 | ACTIVE | ["features"] | ["probability"] |
| DECISION.BRAIN.APPROVE | approve opportunity with brain score | ENG.BRAIN.AI | EXPLAIN.BRAIN.001 | ACTIVE | ["probability", "features"] | ["brainScore"] |
| DECISION.RISK.APPROVE | approve opportunity for risk | ENG.RISK | EXPLAIN.RISK.001 | ACTIVE | ["brainScore"] | ["approved"] |
| DECISION.CAPITAL.ALLOCATE | allocate capital to approved opportunity | ENG.CAPITAL | EXPLAIN.CAPITAL.001 | ACTIVE | ["approved"] | ["capitalAllocated"] |
| DECISION.EXECUTE | execute order | ENG.EXECUTION | EXPLAIN.EXECUTION.001 | ACTIVE | ["capitalAllocated"] | ["order"] |
