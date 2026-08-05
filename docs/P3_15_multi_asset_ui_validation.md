# P3.15 — Multi-Asset UI Validation (Enterprise Architecture Review)

> **Audit Date:** 2025-07-29
> **Scope:** Dashboard V2 (frontend/src/dashboard_v2/) + Shared Layer (frontend/src/shared/) + Trading Cockpit dependencies
> **Reviewer:** Automated Architecture Audit
> **Classification:** FINAL

---

## Executive Summary

Dashboard V2 is **substantially asset-agnostic** in its core architecture. The shared infrastructure layer (`shared/`) was designed from the ground up with a generic instrument model. Most widgets read instrument metadata from canonical objects rather than hardcoded symbols.

### Critical Findings: 1 ❌ Needs Fix
### Improvement Opportunities: 7 🟡 Optional
### Verified Correct: 18 ✅ Already Correct

The single ❌ finding is a minor regression in `RecentTrades.tsx` where portfolio positions are mapped with a hardcoded `"BUY CE"` side string.

---

## 1. 🏗️ Architecture Overview

```
MarketStreamProvider (shared/providers/)
  ├── Generic Instrument Model (shared/types/instrument.ts)
  ├── Generic MarketTick/MarketAnalytics (shared/types/feed.ts)
  ├── Generic Connection State (shared/types/widget-state.ts)
  └── Instrument-Registry + WS/HTTP Fallback Pipeline
  
DashboardProvider (shared/providers/)
  └── Composes MarketStreamProvider + Refresh Manager

Widgets (dashboard_v2/)
  ├── Read from shared context/hooks via instrumentId
  ├── Use WidgetContainer/WidgetBody (asset-agnostic)
  ├── Get instrument info from canonical object
  └── No direct API calls (exception: useOptionChain)
```

---

## 2. 🛠️ Widget Audit

### 2.1 Widget Compatibility Matrix

| Widget | Index | Equity | Futures | Options | Currency | Commodity | Verdict |
|--------|-------|--------|---------|---------|----------|-----------|---------|
| Header | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | Generic |
| CurrentDecisionCard | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | Generic |
| WinningEdgeCard | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | Generic |
| PortfolioCard | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | Generic |
| BrokerConnectionCard | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | Generic |
| OptionChainTable | N/A | N/A | N/A | ✅ | N/A | N/A | Option-only |
| BotLog | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | Generic |
| RecentTrades | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | Generic |
| Latency | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | Generic |

### 2.2 Individual Widget Review

#### ✅ Header (Header.tsx + HeaderMetric.tsx + header/metrics.ts)

**Architecture:** Config-driven. All metrics defined in `HEADER_METRICS` array with `dataSource`, `dataKey`, `formatter`. No hardcoded rendering logic.

```typescript
// Example: Generic metric definition
{
  id: "nifty",
  label: "NIFTY",
  section: "center",
  dataSource: "marketStream",
  dataKey: "ltp",
  formatter: "string",
  fallback: "--",
}
```

🟡 **Note:** Labels like "NIFTY", "BANKNIFTY", "SENSEX" are **configuration**, not hardcoded assumptions. Adding new assets requires adding entries to `HEADER_METRICS`. No widget redesign needed.

#### ✅ CurrentDecisionCard (CurrentDecisionCard.tsx)

**Architecture:** Reads from `CurrentDecisionPayload` which includes a canonical `instrument?: Instrument` object with `symbol`, `exchange`, `segment`, `expiry`, `strike`, `option_type`. The `getSignal()` function maps backend actions (`BUY_CALL`, `BUY_PUT`) to display labels, but this is correct domain logic — the card can display any trade action.

**Signal rendering:** 
- `"BUY CALL"`, `"BUY PUT"`, `"NO TRADE"` — these map backend action codes to human-readable labels
- Adding new actions like `"BUY_FUTURE"`, `"SELL_FUTURE"`, `"BUY_STOCK"` requires only extending the `getSignal()` mapping
- ✅ **No hardcoded NIFTY/BANKNIFTY/CE/PE assumptions**

**Instrument usage:**
- `decision.instrument?.symbol` — available from payload
- ✅ **Reads from canonical object**

#### ✅ WinningEdgeCard (WinningEdgeCard.tsx)

**Architecture:** Pure analytics display — net PnL, win rate, avg win. Zero instrument-specific logic. Works identically across all asset classes.

#### ✅ PortfolioCard (PortfolioCard.tsx)

**Architecture:** Uses `PortfolioPosition` which has generic `symbol: string` field. Displays positions, MTM, equity, cash, exposure. No option-specific assumptions.

#### ✅ BrokerConnectionCard (BrokerConnectionCard.tsx)

**Architecture:** Shows broker connection status, funds, orders, latency. Zero instrument-specific logic. Works across brokers.

#### ✅ OptionChainTable (OptionChainTable.tsx)

**Architecture:** Correctly option-specific. CE/PE/strike/expiry vocabulary **belongs here** — this is the Option Chain widget. Uses `OptionChainRow` type which is correctly scoped.

> **Rule fulfilled:** "Do not flag OptionChainTable for using CE/PE terminology — that is its domain."

⚠️ **However:** The parent `useOptionChain.ts` hook hardcodes NIFTY/BANKNIFTY API endpoints. This is 🟡 **Optional Improvement** — the endpoints could be made configurable, but the hook is correctly isolated to option-specific logic.

#### ✅ BotLog (BotLog.tsx)

**Architecture:** Generic execution log rendering. Uses `ExecutionLogItem` with generic fields (`symbol`, `stage`, `metric`, `value`, `status`). No options terminology in the rendering logic.

#### ❌ RecentTrades (RecentTrades.tsx) — LINE 76: `side: "BUY CE"`

**Issue:** Hardcoded option-specific action string in `mapPositionToTrade()`:

```typescript
// Line 76 in RecentTrades.tsx
side: "BUY CE",
```

**Impact:** Every portfolio position mapped to a trade journey shows `"BUY CE"` regardless of actual position type. This is incorrect for equity, futures, commodity positions.

**Fix:** Derive from the actual position. The `PortfolioPosition` has `side: "LONG" | "SHORT"` and `symbol: string`. For generic display:

```typescript
side: p.side === "LONG" ? "BUY" : "SELL"
```

Or better, include an `action` field in `PortfolioPosition` and derive from it.

**Severity:** ❌ **Needs Fix** — actually incorrect display for non-option positions.

#### ✅ Latency (Latency.tsx)

**Architecture:** Shows pipeline stage latencies. Zero instrument-specific logic. Generic across all asset classes.

---

## 3. 📋 Instrument Usage Matrix

| Component | Reads `instrument` Object | Manual Parsing | Hardcoded Asset | Verdict |
|-----------|--------------------------|----------------|-----------------|---------|
| Header (metrics.ts) | Uses `dataKey` lookup | No | Labels as config | ✅ Config-driven |
| CurrentDecisionCard | ✅ `decision.instrument` | No | No | ✅ Generic |
| WinningEdgeCard | N/A (analytics only) | No | No | ✅ Generic |
| PortfolioCard | Uses `symbol: string` | No | No | ✅ Generic |
| BrokerConnectionCard | N/A (broker status) | No | No | ✅ Generic |
| OptionChainTable | Uses `chain` array | Option domain | CE/PE (correct) | ✅ Domain-correct |
| BotLog | Uses `item.symbol` | No | No | ✅ Generic |
| RecentTrades | Uses `symbol: string` | `"BUY CE"` hardcoded | `"BUY CE"` | ❌ Needs Fix |
| Latency | N/A (pipeline latencies) | No | No | ✅ Generic |

---

## 4. 🔍 Asset Assumption Matrix

### 4.1 Hardcoded NIFTY / BANKNIFTY / INDICES

| File | Line | Occurrence | Classification |
|------|------|------------|----------------|
| `shared/types/instrument.ts` | 46-74 | `CORE_INSTRUMENTS` with NIFTY, BANKNIFTY, INDIA_VIX | ✅ Required (pre-registered) |
| `shared/providers/MarketStreamProvider.tsx` | 173-175 | `CORE_INSTRUMENTS.map(i => i.id)` | ✅ Required (generic) |
| `shared/providers/MarketStreamProvider.tsx` | 207-220 | Legacy `niftyAnalytics`, `bankniftyAnalytics` fallback | 🟡 Optional cleanup |
| `header/metrics.ts` | 57-92 | Labels: "NIFTY", "BANKNIFTY", "SENSEX", "FINNIFTY", "MIDCPNIFTY", "BANKEX" | ✅ Configuration |
| `useOptionChain.ts` | 63-69 | API endpoints `/nifty-option-chain`, `/banknifty-option-chain` | 🟡 Optional generalization |
| `trading_cockpit/types/market.ts` | 6-8 | `nifty: number`, `banknifty: number` | 🟡 Optional: should use Record |
| `Types/Market.ts` | 10-16 | `nifty`, `bankNifty`, `sensex`, `finNifty`, `midcpnifty`, `bankex` fields | 🟡 Optional: should use Record |
| `CurrentDecisionCard.tsx` | 120-122 | `"BUY CALL"`, `"BUY PUT"` | ✅ Domain mapping |

### 4.2 CE / PE Assumptions

| File | Line | Occurrence | Classification |
|------|------|------------|----------------|
| `useOptionChain.ts` | 8,37 | `ce_*`, `pe_*` fields in types | ✅ Option domain |
| `OptionChainTable.tsx` | 76-78 | `CE LTP`, `CE OI`, `PE LTP`, `PE OI` headers | ✅ Option domain |
| `OptionChainTable.tsx` | 82-84 | `CELL_CE`, `CELL_PE` styles | ✅ Option domain |
| `RecentTrades.tsx` | 76 | `side: "BUY CE"` | ❌ **Needs Fix** |
| `feed.ts` | 35-43 | `ce_ltp`, `ce_oi`, `pe_ltp`, `pe_oi` fields | ✅ Option domain (OptionChainEntry) |
| `useTradingCockpitStream.ts` | 681 | `side = text(instrument.option_type ...)` - generic derivation | ✅ Generic |

### 4.3 Strike / Expiry Assumptions

| File | Line | Occurrence | Classification |
|------|------|------------|----------------|
| `OptionChainTable.tsx` | `strike`, `expiry` in headers + footer | ✅ Option domain |
| `useTradingCockpitStream.ts` | 112 | `strike`, `expiry` in `ScannerCandidate` type | 🟡 Optional: could be moved to instrument metadata |
| `RecentTrades.tsx` | 77 | `strike: "--"` | ✅ Correct default for non-option trades |

---

## 5. 🔧 Detailed Findings

### ❌ Finding 1: Hardcoded "BUY CE" in RecentTrades (NEEDS FIX)

**Widget:** RecentTrades
**File:** `frontend/src/dashboard_v2/RecentTrades/RecentTrades.tsx`
**Line:** 76
**Issue:** Portfolio positions are mapped with `side: "BUY CE"` regardless of actual position type.
**Severity:** ❌ Needs Fix
**Recommendation:** Derive side from `p.side` field or add a generic `action` field to `PortfolioPosition`.
**Fix:**
```typescript
// Current (line 76):
side: "BUY CE",

// Recommended:
side: p.side === "LONG" ? "BUY" : "SELL",
```
**Effort:** 5 minutes — single line change.

---

### 🟡 Finding 2: useOptionChain hardcodes NIFTY/BANKNIFTY endpoints

**Widget:** OptionChainTable (indirectly)
**File:** `frontend/src/dashboard_v2/Hooks/useOptionChain.ts`
**Lines:** 63-69
**Issue:** API endpoints are hardcoded to NIFTY and BANKNIFTY only.
**Classification:** 🟡 Optional Improvement
**Recommendation:** Accept instrument ID as parameter and derive endpoint from a config map. However, this is option-specific by design.
**Effort:** 1-2 hours for full generalization.

---

### 🟡 Finding 3: MarketStatusPayload has flat index fields

**Widget:** Header
**File:** `frontend/src/dashboard_v2/Types/Market.ts`
**Lines:** 8-17
**Issue:** Individual fields for each index (`nifty`, `bankNifty`, `sensex`, etc.) instead of a generic `indices` record.
**Classification:** 🟡 Optional Improvement
**Recommendation:** Replace with `indices: Record<string, number | null>` — but this requires backend contract change.
**Effort:** 2-4 hours (backend + frontend contract update).

---

### 🟡 Finding 4: MarketSummary type has flat index fields

**Widget:** Trading Cockpit KPIBar
**File:** `frontend/src/trading_cockpit/types/market.ts`
**Lines:** 5-8
**Issue:** Flat `nifty`, `banknifty` fields instead of generic structure.
**Classification:** 🟡 Optional Improvement
**Recommendation:** Reconcile with shared `MarketTick` type or use generic record structure.
**Effort:** 1-2 hours.

---

### 🟡 Finding 5: Legacy fallback code in MarketStreamProvider

**File:** `frontend/src/shared/providers/MarketStreamProvider.tsx`
**Lines:** 207-220, 247-252
**Issue:** Old code paths check for `niftyAnalytics`/`bankniftyAnalytics`/`niftyOptionChain`/`bankniftyOptionChain` as legacy fallbacks.
**Classification:** 🟡 Optional Improvement
**Recommendation:** Remove legacy fallback paths once backend is confirmed to use new generic format.
**Effort:** 30 minutes.

---

### 🟡 Finding 6: option_type vs side duality in ScannerCandidate

**File:** `frontend/src/dashboard_v2/Hooks/useTradingCockpitStream.ts`
**Line:** 128
**Issue:** `ScannerCandidate` carries both `strike`, `side` fields when option-specific; but also `symbol` for generic identification.
**Classification:** 🟡 Optional Improvement
**Recommendation:** Consider adding an `instrumentType` field or moving option-specific fields to a sub-object for clarity.
**Effort:** 2-3 hours.

---

### 🟡 Finding 7: CORE_INSTRUMENTS as flat array

**File:** `frontend/src/shared/types/instrument.ts`
**Lines:** 46-74
**Issue:** Core instruments are defined as a flat array; adding new assets requires code changes.
**Classification:** 🟡 Optional Improvement
**Recommendation:** Consider making instrument registry dynamic (loaded from backend config endpoint) vs compile-time constant.
**Effort:** 4-8 hours (significant scope).

---

## 6. 📊 Backend Contract Usage

### 6.1 Current Contract Consistency

| Data Type | Backend Returns | Frontend Consumes | Verified |
|-----------|----------------|-------------------|----------|
| CurrentDecision | `instrument` object | ✅ Reads `decision.instrument?.symbol` | ✅ |
| Portfolio | `symbol` as string | ✅ Uses `p.symbol` generically | ✅ |
| Analytics | Flat object | ✅ PnL, win rate only | ✅ |
| Broker | No instrument data | ✅ No instrument dependency | ✅ |
| Option Chain | CE/PE rows | ✅ Fits OptionChainEntry | ✅ |
| Market Tick | instrumentId-based | ✅ Generic tick object | ✅ |

### 6.2 Finding: Instrument object in CurrentDecisionPayload is weakly typed

**File:** `frontend/src/dashboard_v2/Types/currentDecision.ts`
**Lines:** 36-43
**Issue:** The `Instrument` interface has all optional fields (`symbol?`, `tradingsymbol?`, `exchange?`, etc.) and duplicates between frontend types (`currentDecision.ts`) and shared types (`shared/types/instrument.ts`).
**Classification:** 🟡 Optional Improvement
**Recommendation:** Reuse the canonical `Instrument` type from `shared/types/instrument.ts` instead of duplicating in `currentDecision.ts`. Align mandatory fields.
**Effort:** 1 hour.

---

## 7. 📐 UI Scalability Assessment

### 7.1 Mixed Portfolios

**Can Dashboard V2 display mixed portfolios (EQUITY + OPTIONS + FUTURES)?**
- **PortfolioCard:** ✅ Yes — uses generic `symbol` field, shows PnL, quantity, status
- **WinningEdgeCard:** ✅ Yes — pure PnL/win-rate analytics
- **CurrentDecisionCard:** ✅ Yes — uses instrument object, works for any asset
- **RecentTrades:** ❌ Needs Fix — hardcoded "BUY CE" breaks non-option display

**Verdict:** ✅ With one fix, fully capable.

### 7.2 Multiple Exchanges

**Can Dashboard V2 display data from NSE, BSE, MCX simultaneously?**
- **MarketStreamProvider:** ✅ Yes — uses `instrumentId` keys, exchange-agnostic
- **Header:** ✅ Yes — config-driven, just add metrics
- **Widget Container:** ✅ Yes — no exchange-specific logic

**Verdict:** ✅ Fully capable.

### 7.3 Multiple Segments

**Can Dashboard V2 display INDEX, EQUITY, FUTURES, OPTIONS simultaneously?**
- **Shared types:** ✅ Yes — `InstrumentType` is `"INDEX" | "STOCK" | "FUTURE" | "OPTION" | "ETF"`
- **Widgets:** ✅ Yes — no segment-specific logic (except OptionChainTable which is correctly option-only)

**Verdict:** ✅ Fully capable.

### 7.4 Multiple Brokers

**Can Dashboard V2 work with Zerodha, Angel, Upstox, etc.?**
- **BrokerConnectionCard:** ✅ Yes — generic status display
- **DashboardProvider:** ✅ Yes — no broker-specific logic
- **Contracts:** ✅ Yes — broker data comes from dedicated router

**Verdict:** ✅ Fully capable.

---

## 8. 📅 Future Asset Expansion Score

### 8.1 Estimated Work to Add New Asset Class

| Asset Class | Widget Changes | Hook Changes | Formatter Changes | Backend Changes | Contract Changes | Total Effort |
|-------------|---------------|--------------|-------------------|-----------------|------------------|--------------|
| **Equity** | 0 | 0 | 0 | Add instrument config | 0 | **Minimal** |
| **Futures** | 0 | 0 | 0 | Add instrument config | 0 | **Minimal** |
| **Currency** | 0 | 0 | 0 | Add instrument config | 0 | **Minimal** |
| **Commodity** | 0 | 0 | 0 | Add instrument config | 0 | **Minimal** |

### 8.2 Readiness Scores

| Category | Score (0-10) | Notes |
|----------|-------------|-------|
| **Architecture** | 9/10 | Generic instrument model + shared provider pattern |
| **Contracts** | 8/10 | Minor type duplication between currentDecision.ts and shared types |
| **Hooks** | 9/10 | Generic `usePolling<T>`, composable hooks |
| **Components** | 8/10 | One hardcoded "BUY CE" in RecentTrades |
| **Rendering** | 10/10 | WidgetContainer/WidgetBody fully generic |
| **Formatting** | 10/10 | `format.ts` is asset-agnostic |
| **Overall Readiness** | **9/10** | Production-ready for multi-asset with one fix |

---

## 9. ✅ Final Classification

### 9.1 ❌ Needs Fix (1 item)

| # | Widget | File | Issue | Severity | Effort |
|---|--------|------|-------|----------|--------|
| 1 | RecentTrades | `RecentTrades.tsx:76` | Hardcoded `side: "BUY CE"` | Medium | 5 min |

### 9.2 🟡 Optional Improvement (7 items)

| # | Widget/File | Issue | Effort |
|---|------------|-------|--------|
| 1 | `useOptionChain.ts` | Hardcoded NIFTY/BANKNIFTY endpoints | 1-2 hrs |
| 2 | `Types/Market.ts` | Flat index fields vs generic map | 2-4 hrs |
| 3 | `trading_cockpit/types/market.ts` | Flat nifty/banknifty fields | 1-2 hrs |
| 4 | `MarketStreamProvider.tsx` | Legacy fallback code | 30 min |
| 5 | `useTradingCockpitStream.ts` | ScannerCandidate duality | 2-3 hrs |
| 6 | `shared/types/instrument.ts` | Dynamic registry vs static | 4-8 hrs |
| 7 | `Types/currentDecision.ts` | Weak Instrument type (duplicate from shared) | 1 hr |

### 9.3 ✅ Already Correct (18 items)

| # | Component | Reason |
|---|-----------|--------|
| 1 | `shared/types/instrument.ts` | Generic Instrument model with InstrumentType |
| 2 | `shared/types/feed.ts` | Generic MarketTick/MarketAnalytics with instrumentId |
| 3 | `shared/types/widget-state.ts` | Generic connection state + deriveWidgetState |
| 4 | `shared/providers/MarketStreamProvider.tsx` | Generic data pipeline, instrumentId-based |
| 5 | `shared/providers/DashboardProvider.tsx` | Composes providers, no assumptions |
| 6 | `shared/hooks/useMarketStream.ts` | Generic consumption via instrumentId |
| 7 | `shared/components/widget/WidgetContainer.tsx` | Generic container, no asset logic |
| 8 | `shared/components/widget/WidgetBody.tsx` | Generic loading/empty/error states |
| 9 | `shared/utils/executionLogHelpers.ts` | Generic pipeline stage detection |
| 10 | `Header/HeaderMetric.tsx` | Generic label/value component |
| 11 | `CurrentDecisionCard.tsx` | Reads instrument object from payload |
| 12 | `WinningEdgeCard.tsx` | Pure analytics, no instrument assumptions |
| 13 | `PortfolioCard.tsx` | Uses generic symbol field |
| 14 | `BrokerConnectionCard.tsx` | No instrument dependencies |
| 15 | `OptionChainTable.tsx` | Correctly option-specific (within domain) |
| 16 | `BotLog.tsx` | Generic execution log rendering |
| 17 | `Latency.tsx` | Generic pipeline latency display |
| 18 | `Utils/format.ts` | Asset-agnostic formatters |

---

## 10. 📝 Recommended Action Items

### Immediate (P0):
1. **Fix RecentTrades.tsx:76** — Replace `side: "BUY CE"` with derived value from position

### Short-term (P1):
2. **Align Instrument type** — Reuse shared `Instrument` type in `currentDecision.ts`
3. **Clean up legacy paths** — Remove `niftyAnalytics`/`bankniftyAnalytics` fallbacks from MarketStreamProvider

### Medium-term (P2):
4. **Generalize useOptionChain** — Accept instrument ID parameter
5. **Refactor MarketStatusPayload** — Use generic indices record (backend + frontend)

### Long-term (P3):
6. **Dynamic instrument registry** — Load from backend config endpoint

---

## Appendix A: Files Reviewed

| Layer | Files |
|-------|-------|
| **Dashboard V2 Widgets** | `CurrentDecisionCard.tsx`, `WinningEdgeCard.tsx`, `PortfolioCard.tsx`, `BrokerConnectionCard.tsx`, `OptionChainTable.tsx`, `RecentTrades.tsx`, `BotLog.tsx`, `Latency.tsx` |
| **Dashboard V2 Header** | `Header/Header.tsx`, `Header/HeaderMetric.tsx` |
| **Dashboard V2 Hooks** | `usePortfolio.ts`, `useCurrentDecision.ts`, `useAnalytics.ts`, `useDashboard.ts`, `useOptionChain.ts`, `useTradingCockpitStream.ts`, `useBrokerStatus.ts`, `usePolling.ts` |
| **Dashboard V2 Types** | `Market.ts`, `portfolio.ts`, `analytics.ts`, `currentDecision.ts`, `common.ts` |
| **Dashboard V2 Services** | `dashboardApi.ts` |
| **Dashboard V2 Utils** | `format.ts` |
| **Shared Infrastructure** | `types/instrument.ts`, `types/feed.ts`, `types/widget-state.ts`, `hooks/useMarketStream.ts`, `hooks/useConnectionState.ts`, `providers/MarketStreamProvider.tsx`, `providers/DashboardProvider.tsx`, `components/widget/WidgetContainer.tsx`, `components/widget/WidgetBody.tsx`, `utils/executionLogHelpers.ts`, `theme/colors.ts` |
| **Trading Cockpit** | `types/market.ts`, `types/scanner.ts` |
| **AppShell** | `Header/metrics.ts` |
| **Reports** | `hardcoded_values_report.md` |

