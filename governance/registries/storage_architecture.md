# storage_architecture

- **Registry:** STORAGE_ARCHITECTURE
- **Version:** 1.0.0
- **Owner:** Storage
- **Status:** ACTIVE
- **Schema_version:** 1

## Records

| id | store | owner | kind | single_writer | status |
| --- | --- | --- | --- | --- | --- |
| STORE.EVENT.STORE | Event Store | ENG.EXECUTION | append_only | True | ACTIVE |
| STORE.PROJECTION.DASHBOARD | Dashboard Projection | PROJECTION.DASHBOARD | materialized_view | True | ACTIVE |
| STORE.PROJECTION.LEARNING | Learning Projection | PROJECTION.LEARNING | materialized_view | True | ACTIVE |
