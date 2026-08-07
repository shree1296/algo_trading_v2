# engine_runtime_spec

- **Registry:** ENGINE_RUNTIME_SPEC
- **Version:** 1.0.0
- **Owner:** Engine Runtime
- **Status:** ACTIVE
- **Schema_version:** 1

## Records

| id | lifecycle | runtime_class | status |
| --- | --- | --- | --- |
| ENG.MARKET.DATA | START -> INGEST -> PROCESS -> EMIT | ingest | ACTIVE |
| ENG.FEATURE | START -> COMPUTE -> EMIT | compute | ACTIVE |
| ENG.SCANNER | START -> SCAN -> EMIT | compute | ACTIVE |
| ENG.CAPITAL | START -> ALLOCATE -> EMIT | decision | ACTIVE |
| ENG.EXECUTION | START -> PLACE -> FILL -> EMIT | broker | ACTIVE |
