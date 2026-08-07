# ai_governance

- **Registry:** AI_GOVERNANCE
- **Version:** 1.0.0
- **Owner:** Governance
- **Status:** ACTIVE
- **Schema_version:** 1

## Records

| id | rule | severity | status |
| --- | --- | --- | --- |
| RULE.001 | Single owner per field | CRITICAL | ACTIVE |
| RULE.002 | No formula duplication | CRITICAL | ACTIVE |
| RULE.003 | No runtime leakage from governance | CRITICAL | ACTIVE |
| RULE.004 | Acyclic dependency graph | CRITICAL | ACTIVE |
| RULE.005 | Version lineage required for breaking changes | ERROR | ACTIVE |
| RULE.006 | ADR required for breaking architecture change | ERROR | ACTIVE |
| RULE.007 | Backward compatibility mandatory | ERROR | ACTIVE |
| RULE.008 | Additive-only registries | ERROR | ACTIVE |
| RULE.009 | No duplicated business logic | CRITICAL | ACTIVE |
| RULE.010 | No duplicated formulas | CRITICAL | ACTIVE |
| RULE.011 | No duplicated ownership | CRITICAL | ACTIVE |
| RULE.012 | Engine contract conformance | ERROR | ACTIVE |
| RULE.013 | Event schema conformance | ERROR | ACTIVE |
| RULE.014 | Projection consumes versioned events | ERROR | ACTIVE |
