# domain_model

- **Registry:** DOMAIN_MODEL
- **Version:** 1.0.0
- **Owner:** Architecture
- **Status:** ACTIVE
- **Schema_version:** 1

## Records

| id | entity | owner | aggregate_root | lifecycle | state_machine | status | events_emitted |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ENTITY.OPPORTUNITY | Opportunity | ENG.BRAIN.AI | True | CANDIDATE -> EVALUATED -> APPROVED -> ALLOCATED -> EXECUTED -> CLOSED | True | ACTIVE | ["EVENT.OPPORTUNITY.EVALUATED", "EVENT.OPPORTUNITY.APPROVED"] |
| ENTITY.CANDIDATE | Candidate | ENG.SCANNER | True | SCANNED -> EVALUATED -> PROMOTED | True | ACTIVE | ["EVENT.SCANNER.CANDIDATES"] |
| ENTITY.ORDER | Order | ENG.EXECUTION | True | CREATED -> FILLED | REJECTED | True | ACTIVE | ["EVENT.ORDER.CREATED", "EVENT.ORDER.FILLED", "EVENT.ORDER.REJECTED"] |
| ENTITY.POSITION | Position | ENG.PORTFOLIO | True | OPENED -> CLOSED | True | ACTIVE | ["EVENT.POSITION.OPENED", "EVENT.POSITION.CLOSED"] |
| ENTITY.CAPITAL | Capital | ENG.CAPITAL | True | AVAILABLE -> ALLOCATED -> RESERVED | True | ACTIVE | ["EVENT.CAPITAL.ALLOCATED"] |
| ENTITY.MARKET_SNAPSHOT | Market Snapshot | ENG.MARKET.DATA | True | OPEN -> LIVE -> CLOSE | True | ACTIVE | ["EVENT.MARKET.OPEN", "EVENT.MARKET.CLOSE", "EVENT.MARKET.TICK"] |
