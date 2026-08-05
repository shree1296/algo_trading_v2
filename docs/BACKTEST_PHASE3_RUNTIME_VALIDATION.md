# Backtest Phase 3 Runtime Validation

## Scope
This validation covers the newly introduced sandbox execution runtime for Layer 17 strategies and its integration with the historical replay runtime.

## Verified behaviors
- Strategy registration supports multiple versions and explicit version resolution.
- Sandbox execution preserves isolated state per strategy run.
- Timed-out strategies return a timed_out outcome instead of hanging the runtime.
- Failing strategies return a failed outcome with the originating exception type.
- Replay tick events trigger sandbox execution through the event bus.
- Lifecycle initialization registers the sandbox runtime with the shared service registry and dependency container.

## Evidence
Command executed:
- python -m pytest backend_v2/tests/test_backtest_phase3.py -q

Observed result:
- 3 passed in 0.29s
