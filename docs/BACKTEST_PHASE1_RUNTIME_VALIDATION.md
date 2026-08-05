# Backtest Phase 1 Runtime Validation

## Runtime Ownership
- Repository owns persistence of run metadata.
- Projection service owns response shaping into the UI contract.
- Orchestrator owns authoritative lifecycle and submission state.

## Verification Evidence
- Lifecycle registration test confirmed services are present in both the service registry and dependency container.
- Router contract test confirmed submission succeeds and the response payload is compatible with the existing endpoint contract.
- Projection test confirmed the runtime services produce structured summary/trades/equity/metrics/risk/insights outputs.
