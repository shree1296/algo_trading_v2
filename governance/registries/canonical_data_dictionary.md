# canonical_data_dictionary

- **Registry:** CANONICAL_DATA_DICTIONARY
- **Version:** 1.1.0
- **Owner:** Architecture
- **Status:** ACTIVE
- **Schema_version:** 1

## Records

| id | field | owner | type | status | units | description |
| --- | --- | --- | --- | --- | --- | --- |
| FIELD.OPPORTUNITY.BRAIN.SCORE | brainScore | ENG.BRAIN.AI | float | ACTIVE | 0-100 | Composite Brain AI score |
| FIELD.OPPORTUNITY.PROBABILITY | probability | ENG.PROBABILITY | float | ACTIVE | 0-1 | Probability of success |
| FIELD.OPPORTUNITY.CONFIDENCE | confidence | ENG.PROBABILITY | float | ACTIVE | 0-100 | Calibrated confidence |
| FIELD.OPPORTUNITY.EXPECTED.VALUE | expectedValue | ENG.CAPITAL | float | ACTIVE | R | Expected value in R multiples |
| FIELD.OPPORTUNITY.CAPITAL.REQUIRED | capitalRequired | ENG.CAPITAL | float | ACTIVE | base | Capital required for position |
| FIELD.OPPORTUNITY.QTY | qty | ENG.CAPITAL | int | ACTIVE | lots | Position quantity |
| FIELD.OPPORTUNITY.STATUS | status | ENG.PROBABILITY | string | ACTIVE |  | Opportunity lifecycle status |
| FIELD.OPPORTUNITY.RANK | rank | ENG.BRAIN.AI | int | ACTIVE |  | Opportunity rank |
| FIELD.OPPORTUNITY.RANK.DELTA | rankDelta | ENG.BRAIN.AI | int | ACTIVE |  | Change in rank |
| FIELD.DECISION.STATE | decision_state | ENG.CAPITAL | string | ACTIVE |  | Canonical final trading decision (ACCEPT/REJECT/WATCH/WAIT/EXIT/PARTIAL/SCALE_IN/SCALE_OUT) produced by EVEngine._decide |
| FIELD.DECISION.TRACE | decision_trace | ENG.CAPITAL | object | ACTIVE |  | Immutable DecisionTrace artifact produced by EVEngine (single producer) |
| FIELD.RISK.POSITION.SIZE | positionSize | ENG.CAPITAL | float | ACTIVE |  | Position size |
| FIELD.RISK.STOP.LOSS | stopLoss | ENG.RISK | float | ACTIVE |  | Stop loss level |
| FIELD.RISK.TARGET.1 | target1 | ENG.RISK | float | ACTIVE |  | First target |
| FIELD.RISK.TARGET.2 | target2 | ENG.RISK | float | ACTIVE |  | Second target |
| FIELD.CAPITAL.ALLOCATED | capitalAllocated | ENG.CAPITAL | float | ACTIVE |  | Allocated capital |
| FIELD.CAPITAL.RESERVED | reserved | ENG.CAPITAL | float | ACTIVE |  | Reserved capital |
| FIELD.CAPITAL.RISK.BUDGET | riskBudgetUsed | ENG.CAPITAL | float | ACTIVE |  | Risk budget used |
| FIELD.EXECUTION.FILL.PRICE | fillPrice | ENG.EXECUTION | float | ACTIVE |  | Execution fill price |
| FIELD.ANALYTICS.OVERALL.ACCURACY | overallAccuracy | ENG.ANALYTICS | float | ACTIVE |  | Overall accuracy metric |
| FIELD.MARKET.REGIME | regime | ENG.STRATEGY | string | ACTIVE |  | Market regime label |
| FIELD.MARKET.COMPOSITE | compositeStrength | ENG.STRATEGY | float | ACTIVE |  | Market composite strength |
| FIELD.MARKET.BREADTH | breadthScore | ENG.STRATEGY | float | ACTIVE |  | Market breadth score |
