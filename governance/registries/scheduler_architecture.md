# scheduler_architecture

- **Registry:** SCHEDULER_ARCHITECTURE
- **Version:** 1.0.0
- **Owner:** Scheduler
- **Status:** ACTIVE
- **Schema_version:** 1

## Records

| cadence | interval_ms | engines | status |
| --- | --- | --- | --- |
| REALTIME | 0 | ["ENG.MARKET.DATA", "ENG.FEATURE"] | ACTIVE |
| EVENT_DRIVEN | 0 | ["ENG.SCANNER", "ENG.BRAIN.AI", "ENG.RISK"] | ACTIVE |
| PERIODIC_1S | 1000 | ["ENG.PROBABILITY"] | ACTIVE |
| PERIODIC_15S | 15000 | ["ENG.STRATEGY"] | ACTIVE |
| PERIODIC_1M | 60000 | ["ENG.ANALYTICS", "ENG.LEARNING"] | ACTIVE |
