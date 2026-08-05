# Backend Runtime Diagnostic Report

Generated: 2026-07-09T10:15:00.938803

## Summary

- Grade: **WARNING**
- Total Checks: 19
- Passed: 12
- Warnings: 6
- Failed: 0
- Skipped: 0
- Auth Required: 1
- Stream Endpoints: 0
- Execution Time: 65380 ms

## Warning Checks

### Health Endpoint: /health
- Recommendation: Health endpoint returned an unexpected healthy payload.

### Broker Inspection
- Recommendation: KiteClient missing methods: connect, initialize, login, disconnect

### Event Bus Inspection
- Recommendation: EventBus missing attributes: publish, subscribe, unsubscribe

### Learning Inspection
- Recommendation: Some learning components have issues.

### Signal Engine Inspection
- Recommendation: SignalEngineV7 class not found.

### Prediction Tracker Inspection
- Recommendation: PredictionCaptureEngine class not found.

## Recommendations

- KiteClient missing methods: connect, initialize, login, disconnect
- PredictionCaptureEngine class not found.
- SignalEngineV7 class not found.
- Some learning components have issues.
- EventBus missing attributes: publish, subscribe, unsubscribe
- Health endpoint returned an unexpected healthy payload.
- Requires authenticated WebSocket connection.
