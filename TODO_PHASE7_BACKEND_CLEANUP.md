# PHASE 7 — PRODUCTION FINALIZATION & BACKEND DEAD-CODE CLEANUP

## Final Page Scope
1. Dashboard (`/`)
2. Portfolio (`/portfolio`)
3. Market Intelligence (`/market`)
4. AI Learning (`/learning`)
5. Backtesting (`/backtesting`)

## Checklist

### Step 1 — Zero Legacy References (frontend) ✅
- [x] rg.exe for TradingCockpit, dashboard_v2, ScannerCockpit, BotLog, CurrentDecisionCard,
  WinningEdgeCard, useTradingCockpitStream, TradeJourney, ExecutionLog, TradingCockpitProvider,
  BOTLOG_WS_URL → 0 legacy matches (only new production `ScannerCandidates` type remains)
- [x] legacy modules already deleted in prior phases

### Step 2 — Audit Dead Backend APIs
- [ ] Determine usage of bot_log_router, current_decision_router, ai_reasoning_router,
      dashboard_router, monitoring_router per production page
- [ ] Build API Usage Matrix
- [ ] Mark orphan APIs for removal (do NOT delete blindly)

### Step 3 — API Usage Matrix
| API | Dashboard | Portfolio | Market | Learning | Backtesting |
|-----|-----------|-----------|--------|----------|-------------|

### Step 4 — Remove Backend Dead Services (only if no deps)
- [ ] BotLogService
- [ ] CurrentDecisionService
- [ ] Explainability adapters used only by Cockpit
- [ ] WebSocket replay cache
- [ ] Bot log websocket
- [ ] Replay event storage

### Step 5 — Remove Dead EventBus Events
- [ ] SCAN_STARTED, CANDIDATE_FOUND, ORDER_SUBMITTED, BROKER_ACK, POSITION_OPENED,
      TRAILING_STOP, TRADE_CLOSED (audit subscribers first)

### Step 6 — Remove Old DTOs
- [ ] TradeJourney, ScannerStage, ExecutionLogItem, ScannerCandidate, PositionMonitor

### Step 7 — Remove Backend Polling (if unused)
- [ ] setInterval / polling / heartbeat / refresh timer / replay cache

### Step 8 — Verify Production Pages ✅ (frontend done)
- [ ] Only Dashboard, Portfolio, Market, Learning, Backtesting remain

### Step 9 — Shared Components (frontend) ✅
- [ ] shared/hooks, shared/providers, shared/services already refactored

### Step 10 — Loading State Audit (frontend) ✅
- [ ] WidgetState supports loading/error/empty/success

### Step 11 — Remove Remaining Hardcoding (frontend)
- [ ] Audit remaining Dashboard static data

### Step 12 — Performance Audit (frontend)
- [ ] No duplicate polling, shared endpoints

### Step 13 — Backend Ownership
- [ ] every displayed value has single source of truth

### Step 14 — Folder Structure ✅
- [ ] pages/, widgets/, shared/ established

### Step 15 — Production Build
- [ ] npm run lint
- [ ] tsc -b --force
- [ ] npm run build

