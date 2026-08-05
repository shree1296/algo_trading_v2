# Phase I — Monitoring Page Build Plan

## Information Gathered

### Existing Backend Infrastructure
1. `backend_v2/core/runtime_observability.py` — `service_registry_snapshot()` (all services, health, running, uptime), `event_bus_snapshot()` (queue depth, processed, dropped, subscribers)
2. `backend_v2/core/latency_utils.py` — `elapsed_ms()`, `compute_feed_age_ms()`
3. `backend_v2/api/debug_router.py` — 12+ debug endpoints: `/debug/dashboard`, `/debug/live-quotes`, `/debug/subscriptions`, `/debug/websocket-status`, `/debug/eventbus`, `/debug/runtime`, `/debug/pipeline`, `/debug/orders`, `/debug/scanner`, `/debug/database`, `/debug/pipeline-trace`, `/debug/scanner-event-history`
4. `backend_v2/api/debug_metrics_router.py` — `/debug/metrics` (PCR, Max Pain, Flow Bias, Sentiment, etc.)
5. `backend_v2/api/models.py` — `DashboardPipeline`, `DataStatus`, `DashboardHeaderResponse`
6. `frontend/src/dashboard_v2/Hooks/useBrokerStatus.ts` — existing broker status poller

### Existing Frontend Patterns
- `usePollingWithParams` pattern in `option_analytics/hooks/`
- `usePolling` pattern in `dashboard_v2/Hooks/`
- Independent widget structure with memo, loading, error states
- Dark theme (background: #050A14, card: #11151C, border: #262F3D)
- Traffic-light colors: #22C55E (green), #F59E0B (yellow), #EF4444 (red), #64748B (unknown)

## Plan

### Step 1: Backend Monitoring Router
Create `backend_v2/api/monitoring_router.py` with 11 endpoints:
- `GET /api/v1/monitoring/health` — Overall platform health (aggregates all subsystems)
- `GET /api/v1/monitoring/runtime` — Runtime details (status, version, uptime, mode, threads, workers, memory, cpu, connections, gc)
- `GET /api/v1/monitoring/websocket` — WebSocket/feed status (provider, connection, reconnects, heartbeat, latency, msgs/sec, dropped, last tick)
- `GET /api/v1/monitoring/event-bus` — Event bus metrics (published, consumed, queue depth, delay, dropped, slow/fast consumers, last event)
- `GET /api/v1/monitoring/scheduler` — Scheduled jobs (name, last/next run, duration, failures, retries, status)
- `GET /api/v1/monitoring/broker` — Broker status (broker, status, login, session, margin, funds, orders, rejected, api latency, heartbeat)
- `GET /api/v1/monitoring/metrics` — System metrics (cpu, memory, disk, network, threads, open files, db connections, redis, cache, queue)
- `GET /api/v1/monitoring/logs` — Log viewer (timestamp, level, component, message, correlation_id, search, filter, time range)
- `GET /api/v1/monitoring/debug` — Debug endpoints (runtime, pipeline, analytics, database, orders, eventbus, learning, broker)
- `GET /api/v1/monitoring/latency` — Latency dashboard (feed, analytics, scanner, probability, signal, execution, dashboard, total + avg/p95/p99/max/min)
- `GET /api/v1/monitoring/alerts` — Alerts & notifications (critical, warnings, recovered, broker disconnect, feed delay, scheduler failure, high latency, queue overflow, db warning)

### Step 2: Frontend Types
Create `frontend/src/monitoring/types/` (8 files):
- `runtime.ts` — RuntimeHealthResponse
- `websocket.ts` — WebSocketStatusResponse
- `broker.ts` — BrokerMonitoringResponse
- `scheduler.ts` — SchedulerResponse
- `metrics.ts` — SystemMetricsResponse
- `logs.ts` — LogEntry, LogsResponse
- `latency.ts` — LatencyMetricsResponse
- `alerts.ts` — Alert, AlertsResponse

### Step 3: Frontend Services
Create `frontend/src/monitoring/services/monitoringApi.ts` with 11 API functions.

### Step 4: Frontend Provider
Create `frontend/src/monitoring/providers/MonitoringProvider.tsx` with shared state (refreshPaused, autoScroll).

### Step 5: Frontend Hooks
Create `frontend/src/monitoring/hooks/` (11 files):
- `usePlatformHealth.ts` — Overall health strip (1s)
- `useRuntimeHealth.ts` — Runtime monitoring (1s)
- `useWebSocketStatus.ts` — WebSocket/feed status (1s)
- `useEventBus.ts` — Event bus metrics (1s)
- `useScheduler.ts` — Scheduler jobs (5s)
- `useBrokerStatus.ts` — Broker connectivity (1s)
- `useSystemMetrics.ts` — System metrics (2s)
- `useLogs.ts` — Log viewer (1s)
- `useDebugEndpoints.ts` — Debug endpoints (5s)
- `useLatencyMetrics.ts` — Latency dashboard (1s)
- `useSystemAlerts.ts` — Alerts & notifications (1s)

### Step 6: Frontend Components
Create `frontend/src/monitoring/components/` (11 folders):
- `KPIBar/PlatformHealthStrip.tsx` — Overall health KPI strip
- `RuntimeHealth/RuntimeHealthPanel.tsx` — Runtime details
- `WebSocketStatus/WebSocketStatusPanel.tsx` — WebSocket/feed status
- `EventBus/EventBusPanel.tsx` — Event bus metrics
- `Scheduler/SchedulerPanel.tsx` — Scheduled jobs
- `BrokerConnectivity/BrokerConnectivityPanel.tsx` — Broker status
- `SystemMetrics/SystemMetricsPanel.tsx` — System metrics
- `LogViewer/LogViewerPanel.tsx` — Log viewer with tabs
- `DebugEndpoints/DebugEndpointsPanel.tsx` — Debug endpoints
- `LatencyDashboard/LatencyDashboardPanel.tsx` — Latency metrics
- `Alerts/AlertsPanel.tsx` — Alerts & notifications

### Step 7: Frontend Page
Create `frontend/src/monitoring/MonitoringPage.tsx` with full layout.

### Step 8: Integration
- Update `App.tsx` — Add Route `/monitoring` → MonitoringPage
- Update `Sidebar.tsx` — Add "Monitoring" nav item
- Update `application.py` — Register monitoring_router
