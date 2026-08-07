# failure_recovery

- **Registry:** FAILURE_RECOVERY
- **Version:** 1.0.0
- **Owner:** Recovery
- **Status:** ACTIVE
- **Schema_version:** 1

## Records

| id | failure_path | max_retries | fallback | status |
| --- | --- | --- | --- | --- |
| ENG.MARKET.DATA | RETRY | 3 | STALE_MARKET_STATE | ACTIVE |
| ENG.EXECUTION | CIRCUIT_BREAK | 1 | REJECT_ORDER | ACTIVE |
| ENG.CAPITAL | RETRY | 2 | HOLD_ALLOCATION | ACTIVE |
