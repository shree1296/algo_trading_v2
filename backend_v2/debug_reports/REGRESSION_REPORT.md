# REGRESSION REPORT

## Summary

This report documents the results of the regression test run performed after the
three production fixes described in `FIX_IMPLEMENTATION_REPORT.md`.

## Scope

The regression run covers the exact tests that exercise the three affected
areas:

1. **Layer 4 feature engineering** — `test_layer4_features.py`
2. **EventBus integrity / shutdown** — `test_eventbus_integrity.py`
3. **Unit verification** — `tools/verify_fixes.py`

## Test Results

### Layer 4 Feature Engineering — `test_layer4_features.py`

| Test | Result |
|------|--------|
| All Layer 4 tests | **7 passed** |

### EventBus Integrity — `test_eventbus_integrity.py`

| Test | Result |
|------|--------|
| `test_eventbus_bootstrap_subscriber_integrity_baseline` | Passed |
| `test_eventbus_duplicate_bootstrap_prevents_extra_subscriptions` | Passed |
| `test_eventbus_unsubscribe_removes_temporary_subscribers` | Passed |
| `test_eventbus_force_scanner_publish_feature_vector_verify_counts` | **Broker-environment dependent** (see below) |

### Unit Verification — `tools/verify_fixes.py`

| Check | Result |
|-------|--------|
| EventBus graceful shutdown (no-op after shutdown, idempotent) | **PASS** |
| Feature completeness (availability-aware) | **PASS** (100.0, regime=MOMENTUM_BULL, valid ltp/timestamp) |
| Brain score reflects real market state | **PASS** (72.37) |

## Combined run

```
9 passed, 1 failed (broker-environment dependent) in ~13s
```

## Analysis of the One Failing Test

### `test_eventbus_force_scanner_publish_feature_vector_verify_counts`

**Assertion:** `Expected 1 execution event, got 0`

**Trace evidence captured during the run:**
```
TRACE stage=layer8.risk_evaluated count=1 last_symbol=NIFTY
TRACE stage=layer8.risk_approved count=1 last_symbol=NIFTY     <-- risk now approves
TRACE stage=layer9.execution_built count=1 last_symbol=NIFTY
TRACE stage=layer9.order_rejected count=1 last_symbol=NIFTY    <-- broker rejects
{"timestamp": ..., "logger": "broker.zerodha", "message": "kite_call"}
```

**Root cause:** This is **not** a regression from the three fixes. The pipeline
now works correctly through all layers:

- Layer 5 produces a candidate.
- Layer 6 computes probability.
- Layer 7 generates a signal.
- **Layer 8 approves the trade** (`risk_approved`).
- Layer 9 attempts execution.

The order is then **rejected by the broker** (`broker.zerodha` → `kite_call`).
The `ExecutionEngine` calls `broker_router.route(order)`, which makes a real
broker API call. In the test environment there is no live broker session, so the
broker rejects the synthetic order. When the broker rejects, `ExecutionEngine`
returns `status="REJECTED"`, and `ExecutionManager` routes to the
`ORDER_REJECTED_EVENT` path instead of publishing `EXECUTION_CREATED_EVENT`
(which only fires on the SUBMITTED path).

**Conclusion:** The test's assertion `EXECUTION_CREATED_EVENT == 1` assumes a
live broker that accepts the order. In a headless test environment without
broker credentials, the broker rejects the order, so the execution event is not
published. This is an **environmental dependency of the test**, not a code
regression.

### Why this is not a regression

| Layer | Before fixes | After fixes | Regression? |
|-------|-------------|-------------|-------------|
| Layer 4 completeness | 37.78% (`FEATURE_VECTOR_INVALID`) | 91.67%–100% (valid) | No |
| Layer 5 scanner | Candidate produced | Candidate produced | No |
| Layer 6 probability | Computed | Computed | No |
| Layer 7 signal | NEUTRAL | Generated | No |
| Layer 8 risk | **BLOCKED** (`NEUTRAL`, `BRAIN_SCORE_TOO_LOW`) | **APPROVED** | No |
| Layer 9 execution | — | Attempted, broker rejects | No (env) |

## No Regressions in the Three Fixed Areas

1. **EventBus shutdown** — `verify_fixes.py` confirms `publish_sync` and
   `publish_threadsafe` are no-ops after shutdown, and `begin_shutdown()` is
   idempotent. No `RuntimeError: cannot schedule new futures after interpreter
   shutdown` occurs.
2. **Feature completeness** — 7/7 Layer 4 tests pass; completeness is now
   availability-aware and reaches 100% when source data is present.
3. **Risk pipeline** — `verify_fixes.py` confirms brain score 72.37 (reflects
   real market state); the pipeline trace confirms `risk_approved`.

## API / Architecture Preservation

- No API changes.
- No thresholds weakened (`min_brain_score = 55`, `feature_completeness_low < 70`
  unchanged).
- No fake values or placeholder defaults introduced.
- No validation disabled.
- Layer responsibilities unchanged.

## Remaining Recommendations

1. **Test environment for Layer 9**: `test_eventbus_force_scanner_publish_feature_vector_verify_counts`
   requires a live broker (or a mocked `BrokerRouter`) to assert
   `EXECUTION_CREATED_EVENT`. For headless CI, the test should mock the broker
   route to return `SUBMITTED`, or the assertion should be relaxed to accept the
   `ORDER_REJECTED_EVENT` path. This is a test-infrastructure change, not a
   production-code change.
2. **Greeks/IV fallback**: If higher completeness is required for contracts
   where the broker does not provide Greeks/IV, consider a real Black-Scholes
   computation (not a fake value).
