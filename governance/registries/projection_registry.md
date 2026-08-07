# projection_registry

- **Registry:** PROJECTION_REGISTRY
- **Version:** 1.0.0
- **Owner:** Projection
- **Status:** ACTIVE
- **Schema_version:** 1

## Records

| id | projection | owner | service | consumes | produces | refresh_mode | version | status | replay_support |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PROJECTION.DASHBOARD | AI Dashboard | ENG.STRATEGY | dashboard_projection_service | ["EVENT.SCANNER.CANDIDATES", "EVENT.OPPORTUNITY.EVALUATED", "EVENT.CAPITAL.ALLOCATED"] | ["api/dashboard"] | EVENT_DRIVEN | 1.0.0 | ACTIVE | True |
| PROJECTION.MARKET_INTELLIGENCE | Market Intelligence | ENG.STRATEGY | market_intelligence_projection_service | ["EVENT.BREADTH.UPDATED", "EVENT.REGIME.UPDATED", "EVENT.SECTOR.ROTATION.UPDATED"] | ["api/market_intelligence"] | EVENT_DRIVEN | 1.0.0 | ACTIVE | True |
| PROJECTION.LEARNING | AI Learning | ENG.LEARNING | learning_projection_service | ["EVENT.OUTCOME.RESOLVED", "EVENT.LEARNING.PROGRESS", "EVENT.MODEL.UPDATED"] | ["api/learning"] | EVENT_DRIVEN | 1.0.0 | ACTIVE | True |
