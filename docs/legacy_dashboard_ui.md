# Legacy Dashboard UI — Complete Code Reference

> **Route:** `http://127.0.0.1:5173/` (root `/`)
>
> This document captures all frontend code related to the legacy dashboard UI served at the root route. The app is a React + TypeScript + Vite project using Tailwind CSS, AG Grid, Recharts, and Lucide React icons. Data is fetched via HTTP polling, WebSocket streams, and SSE polling from a backend at `http://127.0.0.1:8000`.

---

## Table of Contents

1. [Entry Point & Routing](#1-entry-point--routing)
2. [Legacy Dashboard (Route `/`)](#2-legacy-dashboard-route-)
3. [KPICards Component](#3-kpicards-component)
4. [OrdersTable Component](#4-orderstable-component)
5. [LiveScanner Component](#5-livescanner-component)
6. [NiftyCard Component](#6-niftycard-component)
7. [BankNiftyCard Component](#7-bankniftycard-component)
8. [OptionChainTable Component](#8-optionchaintable-component)
9. [Sidebar Component](#9-sidebar-component)
10. [AILearning Component (Route `/ai-learning`)](#10-ailearning-component-route-ai-learning)
11. [Hooks](#11-hooks)
12. [Services & Config](#12-services--config)
13. [CSS Entry](#13-css-entry)

---

## 1. Entry Point & Routing

### `src/main.tsx`

```tsx
import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import "./index.css";

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
```

### `src/index.html`

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <link rel="icon" type="image/svg+xml" href="/favicon.svg" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>frontend</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>
```

### `src/App.tsx`

The root `App` component defines three routes:

- **`/`** — Legacy Dashboard (Sidebar + Dashboard)
- **`/dashboard-v2/*`** — New Dashboard V2 (separate from legacy)
- **`/ai-learning`** — AI Learning page (Sidebar + AILearning)
- **`/history`** — Placeholder page
- **`*`** — Fallback redirects to `/dashboard-v2`

Key routing structure:
```tsx
function App() {
  return (
    <Router>
      <Suspense fallback={<div>Initializing Terminal Modules...</div>}>
        <Routes>
          {/* Legacy Dashboard — root route */}
          <Route path="/" element={
            <div className="flex flex-row bg-white h-screen w-full overflow-hidden">
              <Sidebar />
              <main className="flex-1 overflow-auto bg-white">
                <Dashboard />
              </main>
            </div>
          } />

          {/* Dashboard V2 */}
          <Route path="/dashboard-v2/*" element={<DashboardV2 />} />

          {/* AI Learning */}
          <Route path="/ai-learning" element={
            <div className="flex flex-row bg-white h-screen w-full overflow-hidden">
              <Sidebar />
              <main className="flex-1 overflow-auto bg-white">
                <AILearning />
              </main>
            </div>
          } />

          <Route path="/history" element={<div>Trade History Archive Locked</div>} />
          <Route path="*" element={<Navigate to="/dashboard-v2" replace />} />
        </Routes>
      </Suspense>
    </Router>
  );
}
```

---

## 2. Legacy Dashboard (Route `/`)

**File:** `src/components/Dashboard.tsx`

Static layout with 4 sections stacked vertically:

1. **KPICards** — 6 KPI metric cards
2. **OrdersTable** — Active orders in AG Grid
3. **LiveScanner** — Scanner with AI learning progress, AG Grid, and pipeline funnels
4. **NiftyCard + BankNiftyCard** — Split into 2-column grid on 2xl screens

```tsx
const Dashboard: React.FC = () => {
  return (
    <div className="flex flex-col gap-8 p-8 bg-white">
      <KPICards />
      <OrdersTable />
      <LiveScanner />
      <div className="grid grid-cols-1 2xl:grid-cols-2 gap-6">
        <NiftyCard />
        <BankNiftyCard />
      </div>
    </div>
  );
};
```

---

## 3. KPICards Component

**File:** `src/components/KPICards.tsx`

- **Data Source:** HTTP GET to `${API_BASE}/debug/dashboard` every 2 seconds
- **6 Cards:** Available Capital, Scanner Signals, Ready Signals, Average Win Rate, AI Learning Score, Best Win Rate
- **States:** Loading, Error (shows `—`), and data display
- **Icons:** Wallet, Activity, Target, Percent, Brain, Award (all from lucide-react)

```tsx
interface Stats {
  available_capital: number;
  scanner_signals: number;
  ready_signals: number;
  average_winrate: number;
  ai_learning_score: number;
  best_winrate: number;
}

// Polls /debug/dashboard every 2 seconds
// Maps response fields to dashboard schema
```

---

## 4. OrdersTable Component

**File:** `src/components/OrdersTable.tsx`

- **Data Source:** HTTP GET to `${API_BASE}/debug/orders` every 2 seconds
- **Grid:** AG Grid with Alpine theme, `theme="legacy"`
- **Columns:** Order ID, Symbol, Signal, Entry, Current, Target, Stoploss, Qty, Status, PnL (computed via valueGetter)
- **Empty State:** "No Active Orders" message centered in grid
- **Row ID:** Uses `order_id` for getRowId

```tsx
interface OrderData {
  order_id: string;
  symbol: string;
  signal: string;
  entry_price: number;
  current_price: number;
  target_price: number;
  stoploss_price: number;
  quantity: number;
  status: string;
  pnl: number;
}
```

---

## 5. LiveScanner Component

**File:** `src/components/LiveScanner.tsx`

This is the largest legacy component with multiple sub-sections:

### Data Sources:
1. **HTTP Polling:** `/debug/scanner` and `/debug/dashboard` on mount
2. **SSE Polling:** `useScannerSseStream` hook polls `/debug/scanner` every 2 seconds

### Sections:

#### a. Header Badges
- Scanned Count, Rejected Count, Watchlist Count, Tradeable Count, Max Win Rate
- Live streaming indicator dot

#### b. AI Learning Progress Section
- 6 Learning Cards: Predictions (collected/required), Learning %, Patterns Learned, Current Accuracy, Est. Completion, Avg. Win Rate
- Progress bar with gradient fill

#### c. AG Grid Table (Scanner Opportunities)
- **Columns:** Symbol, Entry, Target, Trend (signal/transaction_type)
- **Empty State:** Animated bouncing dots with "Scanner Active: Analyzing Option Chains..."
- **Market Closed Overlay:** Semi-transparent overlay when `marketStatus === "CLOSED"`
- **Row ID:** `${symbol}-${expiry}`

#### d. Institutional Discovery Pipeline
- Funnel visualization with: Options Scanned → Passed Liquidity → Passed Flow Filters → Passed Regime Filters → Candidates Identified

#### e. AI Prediction & Learning Pipeline
- Funnel visualization with: Captured → Resolved → Patterns Learned → Adaptive AI Version

### Interfaces:
```tsx
interface Opportunity {
  symbol: string;
  expiry: string;
  signal: string;
  transaction_type?: string;
  entry: number;
  current: number;
  target: number;
  sl: number;
  brain_score: number;
  winrate: number;
  lot_size: number;
}

interface LearningStats {
  predictions_collected: number;
  predictions_required: number;
  accuracy: number;
  patterns_learned: number;
  patterns_validated: number;
  learning_status: string;
  completion_percent: number;
  estimated_days: number;
  total_pnl: number;
}

interface AIDecisionFunnel {
  scanned: number;
  passed_liquidity: number;
  passed_flow_filters: number;
  passed_regime_filters: number;
  passed_risk_filters: number;
  passed_entry_threshold: number;
  captured: number;
  resolved: number;
}
```

---

## 6. NiftyCard Component

**File:** `src/components/NiftyCard.tsx`

- **Data Sources:**
  - WebSocket via `useIndexStream()` hook (nifty, niftyAnalytics, niftyOptionChain, connected, latencyMs)
  - HTTP GET to `${API_BASE}/api/v1/market/nifty-expiries` once for expiry list
- **Sections:**
  - Status Badge (LIVE/DATA with timestamp + latency)
  - Spot LTP display
  - 5 Metric Cards: PCR, Max Pain, Sentiment, Market Regime, ATM Strike
  - NIFTY Option Chain with expiry dropdown selector
  - Footer: Anomaly Detection + Regime
- **Loading State:** Animated skeleton (pulsing placeholders)
- **Empty State:** Shows skeleton until WebSocket or polling provides data

---

## 7. BankNiftyCard Component

**File:** `src/components/BankNiftyCard.tsx`

Mirror of NiftyCard but for BANKNIFTY:
- **Data Sources:**
  - WebSocket via `useIndexStream()` hook (banknifty, bankniftyAnalytics, bankniftyOptionChain)
  - HTTP GET to `${API_BASE}/api/v1/market/banknifty-expiries` once for expiry list
- ATM strike rounded to nearest 100 (vs Nifty's 50)

---

## 8. OptionChainTable Component

**File:** `src/components/OptionChainTable.tsx`

Shared AG Grid table used by both NiftyCard and BankNiftyCard.

- **Props:** `title`, `data: OptionData[]`, `atm?: number`, `hasData?: boolean`
- **Columns:** CE OI, CE Volume, CE LTP, Strike (highlighted if ATM), PE LTP, PE Volume, PE OI
- **Behavior:** Scrolls to ATM strike row on data update
- **Empty State:** "Waiting for market data..." when no data
- **Row ID:** Uses `strike` as unique row ID

```tsx
interface OptionData {
  strike: number;
  ce_ltp: number;
  ce_oi: number;
  ce_volume: number;
  pe_ltp: number;
  pe_oi: number;
  pe_volume: number;
}
```

---

## 9. Sidebar Component

**File:** `src/components/Sidebar.tsx`

Fixed-width (w-56) sidebar with:
- **Header:** App logo + "ALGO TRADING V2" + "Institutional Grade Terminal"
- **Navigation:** Dashboard (`/`), AI Learning (`/ai-learning`), Trade History (`/history`) — uses NavLink with active state highlighting
- **Start Algo Button:** POST to `/api/v1/scanner/start`, disabled when algo is locked
- **Lock Status:** Shows lock reason + prediction progress bar (toward 1000 milestone)
- **Shutdown Button:** POST to `/api/v1/scanner/stop` with confirmation dialog
- **System Status:** Network indicator (green pulse dot + "Stable")

Data polling: Fetches `/api/v1/market/dashboard` + `/debug/runtime` every 15 seconds for algo lock status.

---

## 10. AILearning Component (Route `/ai-learning`)

**File:** `src/components/AILearning.tsx`

- **Data Source:** HTTP GET to `${API_BASE}/debug/ai-learning-page` on mount plus WebSocket via `useMarketStream`
- **4 Tabs:** Learning Progress, Pattern Library, Regime Analytics, Model Evolution
- **Charts:** Uses Recharts (LineChart, BarChart with ResponsiveContainer)

### Tab Breakdown:
| Tab | Content |
|-----|---------|
| Progress | Live cycle status with progress bar, Market Coverage, Total Dataset Growth |
| Patterns | Promoted Pattern Suggestions (CRITICAL/OPTIMIZE/INFO) with winrate impact |
| Regime Analytics | Bar chart of winrate by market regime |
| Model Evolution | Learning curve line chart + version history |

### Sidebar Panels:
- Learning Quality Scorecard (4 metrics with progress bars)
- Status Certificate (when cycle completed)
- Quick Stats (Session Wins/Losses)

```tsx
interface AILearningData {
  version: string;
  learning_confidence: number;
  learning_quality: {
    score: number;
    dataset_coverage: number;
    pattern_stability: number;
    regime_coverage: number;
    outcome_confidence: number;
  };
  live_progress: {
    current_phase: string;
    status: string;
    progress_pct: number;
    eta_minutes: number;
    phases?: Record<string, { observed: number; coverage_pct: number }>;
    last_cycle_stats?: {
      date: string;
      dataset_growth: number;
      patterns_promoted: number;
      accuracy: number;
    };
  };
  report: {
    total_records: number;
    regime_accuracy: Record<string, number>;
    overall_accuracy: number;
  };
  suggestions: Array<{
    type: string;
    message: string;
    expected_winrate_improvement: number;
  }>;
  learning_curve: Array<{
    timestamp: string;
    cumulative_accuracy: number;
  }>;
  status?: string;
}
```

---

## 11. Hooks

### `src/hooks/useIndexStream.ts`

Primary data hook for NiftyCard and BankNiftyCard.

- **WebSocket:** Connects to `ws://127.0.0.1:8000/api/v1/ws/index-stream`
- **HTTP Polling Fallback:** Polls `/api/v1/market/index-cards` every 500ms (only fills data gaps where WebSocket hasn't provided values)
- **Message Types Handled:**
  - `snapshot` — Initial full snapshot (indices, analytics, option chains)
  - `tick` — Real-time tick for single symbol (computes latency)
  - `heartbeat` — Server keepalive (no update)
  - `analytics_update` — PCR, sentiment, max pain, regime
  - `option_chain_update` — Full option chain data
- **Auto-Reconnect:** 2-second backoff on disconnect

**Exported Types:**
```tsx
export interface IndexTickData { ltp: number; volume: number; oi: number; timestamp: number; }
export interface IndexAnalyticsData { pcr: number | null; max_pain: number | null; sentiment: string; regime: string; chain_quality: Record<string, any>; atm: number; spot: number; expiry: string | null; }
export interface IndexOptionChainEntry { strike: number; expiry: string; ce_ltp: number; ce_oi: number; ce_volume: number; pe_ltp: number; pe_oi: number; pe_volume: number; [key: string]: any; }
export interface IndexOptionChainData { atm: number; spot: number; pcr: number | null; max_pain: number | null; expiry: string | null; chain: IndexOptionChainEntry[]; }
export interface IndexStreamState { connected: boolean; latencyMs: number | null; nifty: IndexTickData | null; banknifty: IndexTickData | null; niftyAnalytics: IndexAnalyticsData | null; bankniftyAnalytics: IndexAnalyticsData | null; niftyOptionChain: IndexOptionChainData | null; bankniftyOptionChain: IndexOptionChainData | null; }
```

### `src/hooks/useScannerSseStream.ts`

Used by LiveScanner component.

- **Mechanism:** HTTP polling (not SSE) via `fetch()` to `/debug/scanner` every 2 seconds
- **Callback:** Calls `onMessage` with parsed JSON response
- **Host Resolution:** Uses `localhost` when origin is `127.0.0.1`

### `src/hooks/useScannerStream.ts`

WebSocket-based scanner stream (not actively used in legacy Dashboard; used by LiveScanner's comment-out import).

- Connects to `ws://localhost:8000/api/v1/ws/scanner`
- Exponential backoff reconnection (up to 10 retries, max 5s delay)

### `src/hooks/useMarketStream.ts`

Used by AILearning component for real-time model updates.

- Connects to `ws://localhost:8000/api/v1/ws/market`
- Handles: `MODEL_UPDATED_EVENT`, `PATTERN_LIBRARY_UPDATED_EVENT`, `ANALYTICS_UPDATED_EVENT`
- Exponential backoff reconnection (up to 5 retries, max 5s delay)

---

## 12. Services & Config

### `src/config/api.ts`

```tsx
export const API_BASE = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";
```

### `src/services/api.ts`

```tsx
import axios from "axios";

const api = axios.create({
    baseURL: "http://127.0.0.1:8000"
});

export default api;
```

---

## 13. CSS Entry

**File:** `src/index.css`

The base CSS entry (contents not included in this document but referenced in `main.tsx`). Tailwind classes are used throughout all components.

---

## Backend API Endpoints Consumed

| Endpoint | Method | Used By | Frequency |
|---|---|---|---|
| `/api/v1/market/nifty-expiries` | GET | NiftyCard | Once |
| `/api/v1/market/banknifty-expiries` | GET | BankNiftyCard | Once |
| `/api/v1/market/index-cards` | GET | useIndexStream (polling) | Every 500ms |
| `/api/v1/ws/index-stream` | WebSocket | useIndexStream | Persistent |
| `/debug/dashboard` | GET | KPICards, LiveScanner | Every 2s |
| `/debug/orders` | GET | OrdersTable | Every 2s |
| `/debug/scanner` | GET | LiveScanner (SSE hook) | Every 2s |
| `/api/v1/market/dashboard` | GET | Sidebar | Every 15s |
| `/debug/runtime` | GET | Sidebar | Every 15s |
| `/api/v1/scanner/start` | POST | Sidebar (Start Algo) | On click |
| `/api/v1/scanner/stop` | POST | Sidebar (Shutdown) | On click |
| `/debug/ai-learning-page` | GET | AILearning | Once |
| `/api/v1/ws/market` | WebSocket | AILearning (useMarketStream) | Persistent |
| `/api/v1/ws/scanner` | WebSocket | useScannerStream | Not actively used |
| `/api/v1/zerodha/margins` | GET | LiveScanner | Once |

---

## Architecture Summary

```
index.html
  └── main.tsx
       └── App.tsx (Router + Suspense)
            ├── Route "/" → Sidebar + Dashboard
            │                    ├── KPICards (HTTP /debug/dashboard, 2s)
            │                    ├── OrdersTable (HTTP /debug/orders, 2s)
            │                    ├── LiveScanner (HTTP /debug/scanner + SSE poll, 2s)
            │                    │    └── useScannerSseStream
            │                    └── NiftyCard + BankNiftyCard
            │                         ├── useIndexStream (WebSocket + HTTP poll 500ms)
            │                         │    └── ws://host:8000/api/v1/ws/index-stream
            │                         │    └── HTTP /api/v1/market/index-cards (fallback)
            │                         ├── HTTP /api/v1/market/{index}-expiries (once)
            │                         └── OptionChainTable (shared AG Grid)
            │
            ├── Route "/dashboard-v2/*" → DashboardV2 (separate, not legacy)
            │
            ├── Route "/ai-learning" → Sidebar + AILearning
            │                            ├── HTTP /debug/ai-learning-page (once)
            │                            └── useMarketStream (WebSocket)
            │                                 └── ws://host:8000/api/v1/ws/market
            │
            └── Route "*" → Navigate to /dashboard-v2
```

