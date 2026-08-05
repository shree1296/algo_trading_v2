# Opportunities Page — Complete File Reference

## Generated: All Opportunities-related files documented

---

## File Inventory

### Frontend: Page
| # | File | Purpose |
|---|------|---------|
| 1 | `frontend/src/opportunities/OpportunitiesPage.tsx` | Main page layout |

### Frontend: Types
| # | File | Purpose |
|---|------|---------|
| 2 | `frontend/src/opportunities/types/opportunity.ts` | All opportunity type definitions |

### Frontend: Services
| # | File | Purpose |
|---|------|---------|
| 3 | `frontend/src/opportunities/services/opportunityApi.ts` | API service (6 endpoints) |

### Frontend: Hooks
| # | File | Purpose |
|---|------|---------|
| 4 | `frontend/src/opportunities/hooks/useOpportunities.ts` | Main list hook |
| 5 | `frontend/src/opportunities/hooks/useOpportunitySummary.ts` | KPI summary hook |
| 6 | `frontend/src/opportunities/hooks/useOpportunityFilters.ts` | Filter state hook |
| 7 | `frontend/src/opportunities/hooks/useOpportunityDetails.ts` | Detail drawer hook (5 sub-calls) |

### Frontend: Components (Top-level)
| # | File | Purpose |
|---|------|---------|
| 8 | `frontend/src/opportunities/components/KPIBar/OpportunityKPIBar.tsx` | 7-metric KPI strip |
| 9 | `frontend/src/opportunities/components/Filters/OpportunityFiltersBar.tsx` | Filter bar with toggles + selects |
| 10 | `frontend/src/opportunities/components/OpportunityTable/OpportunityTable.tsx` | Main data table (13 columns) |
| 11 | `frontend/src/opportunities/components/OpportunityDrawer/OpportunityDrawer.tsx` | Detail drawer container |

### Frontend: Components (Drawer Sections)
| # | File | Purpose |
|---|------|---------|
| 12 | `frontend/src/opportunities/components/AIExplanation/AIExplanation.tsx` | AI explanation section |
| 13 | `frontend/src/opportunities/components/RiskMetrics/RiskMetrics.tsx` | Risk metrics (11 fields) |
| 14 | `frontend/src/opportunities/components/TechnicalSnapshot/TechnicalSnapshot.tsx` | Technical snapshot (9 fields) |
| 15 | `frontend/src/opportunities/components/SupportingSignals/SupportingSignals.tsx` | Supporting signals + confidence drivers |
| 16 | `frontend/src/opportunities/components/ContradictingSignals/ContradictingSignals.tsx` | Contradicting signal flags |
| 17 | `frontend/src/opportunities/components/HistoricalPerformance/HistoricalPerformance.tsx` | Historical performance (8 fields) |
| 18 | `frontend/src/opportunities/components/ExecutionReadiness/ExecutionReadiness.tsx` | Execution readiness (3 status + 3 details) |

### Frontend: Trading Cockpit Integration
| # | File | Purpose |
|---|------|---------|
| 19 | `frontend/src/trading_cockpit/hooks/useOpportunityQueue.ts` | Opportunity queue from WebSocket stream |
| 20 | `frontend/src/trading_cockpit/components/Opportunities/OpportunityQueue.tsx` | Opportunity queue widget |

### Backend
| # | File | Purpose |
|---|------|---------|
| 21 | `backend_v2/layer19_capital/opportunity_allocator.py` | Opportunity prioritization engine |

---

## File Contents

---

### 1. `frontend/src/opportunities/OpportunitiesPage.tsx`

```tsx
import { useState, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import OpportunityKPIBar from "./components/KPIBar/OpportunityKPIBar";
import OpportunityFiltersBar from "./components/Filters/OpportunityFiltersBar";
import OpportunityTable from "./components/OpportunityTable/OpportunityTable";
import OpportunityDrawer from "./components/OpportunityDrawer/OpportunityDrawer";
import { useOpportunityFilters } from "./hooks/useOpportunityFilters";

export default function OpportunitiesPage() {
  const { filters, setFilter, resetFilters } = useOpportunityFilters();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const navigate = useNavigate();

  const handleSelect = useCallback((id: string | null) => {
    setSelectedId(id);
  }, []);

  const handleCloseDrawer = useCallback(() => {
    setSelectedId(null);
  }, []);

  return (
    <div
      style={{
        height: "100%",
        width: "100%",
        background: "#050A14",
        color: "#F8FAFC",
        display: "flex",
        flexDirection: "column",
        overflow: "hidden",
      }}
    >
      <div
        style={{
          flex: 1,
          display: "flex",
          flexDirection: "column",
          overflow: "hidden",
          padding: "0 14px",
        }}
      >
        <OpportunityKPIBar />
        <OpportunityFiltersBar
          filters={filters}
          onFilterChange={setFilter}
          onReset={resetFilters}
        />
        <div style={{ flex: 1, display: "flex", gap: 0, overflow: "hidden" }}>
          <div style={{ flex: 1, overflow: "hidden" }}>
            <OpportunityTable
              filters={filters}
              selectedId={selectedId}
              onSelect={handleSelect}
            />
          </div>
          {selectedId && (
            <OpportunityDrawer
              opportunityId={selectedId}
              onClose={handleCloseDrawer}
            />
          )}
        </div>
      </div>
    </div>
  );
}
```

---

### 2. `frontend/src/opportunities/types/opportunity.ts`

```ts
/** An opportunity row returned by the backend (pre-ranked) */
export interface Opportunity {
  rank: number;
  id: string;
  symbol: string;
  instrument: string;
  direction: 'Bullish' | 'Bearish' | 'Neutral';
  strategy: string;
  probability: number;
  confidence: number;
  expectedValue: number;
  brainScore: number;
  risk: 'LOW' | 'MEDIUM' | 'HIGH';
  liquidity: number;
  rewardRisk: number;
  action: 'BUY' | 'SELL' | 'WATCH' | 'PASS';
  expiry: string;
  currentPrice: number;
  entry: number;
  stopLoss: number;
  target1: number;
  target2: number;
  target3: number;
  badge?: 'NEW' | 'IMPROVING' | 'EXECUTING' | 'EXPIRED';
  lastEvaluated: string;
  pinned?: boolean;
}

/** Summary of the opportunity universe */
export interface OpportunitySummary {
  totalOpportunities: number;
  tradable: number;
  watchlist: number;
  averageConfidence: number;
  averageEV: number;
  marketBias: string;
  activeStrategies: string[];
}

/** Detail for a single opportunity (drawer) */
export interface OpportunityDetail {
  id: string;
  summary: {
    symbol: string;
    instrument: string;
    expiry: string;
    currentPrice: number;
    direction: string;
    strategy: string;
    rank: number;
    recommendation: string;
    confidence: number;
    expectedValue: number;
  };
  aiExplanation: {
    marketRegime: string;
    supportingFactors: string[];
    pattern: string;
    flow: string;
    gamma: string;
    oiShift: string;
    momentum: string;
    volume: string;
    pcr: string;
    liquidity: string;
    confidence: number;
  };
  risk: {
    entry: number;
    stopLoss: number;
    target1: number;
    target2: number;
    target3: number;
    risk: number;
    reward: number;
    rewardRisk: number;
    kellyPercent: number;
    suggestedCapital: number;
    holdingTime: string;
  };
  technical: {
    currentTrend: string;
    vwap: number;
    emaAlignment: string;
    rsi: number;
    atr: number;
    ivRank: number;
    pcr: number;
    maxPain: number;
    oiConcentration: number;
  };
  supportingSignals: {
    scannerAgreement: number;
    brainScore: number;
    probability: number;
    featureCount: number;
    patternMatch: string;
    confidenceDrivers: { driver: string; value: string }[];
  };
  contradictingSignals: {
    highIv: boolean;
    weakBreadth: boolean;
    resistance: boolean;
    lowLiquidity: boolean;
    negativeDivergence: boolean;
    explanation: string;
  };
  history: {
    pastSimilarSetups: number;
    winRate: number;
    averageWin: number;
    averageLoss: number;
    maxDrawdown: number;
    profitFactor: number;
    sharpe: number;
    numberOfTrades: number;
  };
  execution: {
    brokerReady: boolean;
    riskApproved: boolean;
    marginAvailable: boolean;
    orderType: string;
    positionSize: number;
    executionStatus: string;
  };
}

/** Filter state */
export interface OpportunityFilters {
  instrument: string[];
  confidence: string;
  expectedValue: string;
  strategy: string[];
  direction: string[];
  marketRegime: string[];
  search: string;
}
```

---

### 3. `frontend/src/opportunities/services/opportunityApi.ts`

```ts
import axios from "axios";
import { API_BASE } from "../../config/api";
import type { Opportunity, OpportunitySummary, OpportunityDetail } from "../types/opportunity";

const api = axios.create({
  baseURL: API_BASE,
  timeout: 15000,
});

/** GET /opportunities — backend-ranked list */
export async function getOpportunities(): Promise<Opportunity[]> {
  const resp = await api.get<Opportunity[]>("/api/v1/opportunities");
  return resp.data;
}

/** GET /opportunities/summary */
export async function getOpportunitySummary(): Promise<OpportunitySummary> {
  const resp = await api.get<OpportunitySummary>("/api/v1/opportunities/summary");
  return resp.data;
}

/** GET /opportunities/{id} */
export async function getOpportunityDetail(id: string): Promise<OpportunityDetail> {
  const resp = await api.get<OpportunityDetail>(`/api/v1/opportunities/${id}`);
  return resp.data;
}

/** GET /opportunities/{id}/risk */
export async function getOpportunityRisk(id: string): Promise<OpportunityDetail['risk']> {
  const resp = await api.get<OpportunityDetail['risk']>(`/api/v1/opportunities/${id}/risk`);
  return resp.data;
}

/** GET /opportunities/{id}/technical */
export async function getOpportunityTechnical(id: string): Promise<OpportunityDetail['technical']> {
  const resp = await api.get<OpportunityDetail['technical']>(`/api/v1/opportunities/${id}/technical`);
  return resp.data;
}

/** GET /opportunities/{id}/history */
export async function getOpportunityHistory(id: string): Promise<OpportunityDetail['history']> {
  const resp = await api.get<OpportunityDetail['history']>(`/api/v1/opportunities/${id}/history`);
  return resp.data;
}

/** GET /opportunities/{id}/execution */
export async function getOpportunityExecution(id: string): Promise<OpportunityDetail['execution']> {
  const resp = await api.get<OpportunityDetail['execution']>(`/api/v1/opportunities/${id}/execution`);
  return resp.data;
}
```

---

### 4. `frontend/src/opportunities/hooks/useOpportunities.ts`

```ts
import { usePolling } from "../../dashboard_v2/Hooks/usePolling";
import { getOpportunities } from "../services/opportunityApi";

export function useOpportunities() {
  const { data, isLoading, error, refresh } = usePolling(getOpportunities, {
    initialLoading: true,
    errorMessage: "Opportunities unavailable",
  });

  return {
    opportunities: data ?? [],
    loading: isLoading,
    error,
    refresh,
  };
}
```

---

### 5. `frontend/src/opportunities/hooks/useOpportunitySummary.ts`

```ts
import { usePolling } from "../../dashboard_v2/Hooks/usePolling";
import { getOpportunitySummary } from "../services/opportunityApi";

export function useOpportunitySummary() {
  const { data, isLoading, error, refresh } = usePolling(getOpportunitySummary, {
    initialLoading: true,
    errorMessage: "Opportunity summary unavailable",
  });

  return {
    summary: data,
    loading: isLoading,
    error,
    refresh,
  };
}
```

---

### 6. `frontend/src/opportunities/hooks/useOpportunityFilters.ts`

```ts
import { useState, useCallback } from "react";
import type { OpportunityFilters } from "../types/opportunity";

const defaultFilters: OpportunityFilters = {
  instrument: [],
  confidence: "All",
  expectedValue: "All",
  strategy: [],
  direction: [],
  marketRegime: [],
  search: "",
};

export function useOpportunityFilters() {
  const [filters, setFilters] = useState<OpportunityFilters>(defaultFilters);

  const setFilter = useCallback(<K extends keyof OpportunityFilters>(key: K, value: OpportunityFilters[K]) => {
    setFilters((prev) => ({ ...prev, [key]: value }));
  }, []);

  const resetFilters = useCallback(() => {
    setFilters(defaultFilters);
  }, []);

  return { filters, setFilter, resetFilters };
}
```

---

### 7. `frontend/src/opportunities/hooks/useOpportunityDetails.ts`

```ts
import { useState, useEffect, useCallback } from "react";
import type { OpportunityDetail } from "../types/opportunity";
import {
  getOpportunityDetail,
  getOpportunityRisk,
  getOpportunityTechnical,
  getOpportunityHistory,
  getOpportunityExecution,
} from "../services/opportunityApi";

export interface OpportunityDetailsState {
  detail: OpportunityDetail | null;
  risk: OpportunityDetail['risk'] | null;
  technical: OpportunityDetail['technical'] | null;
  history: OpportunityDetail['history'] | null;
  execution: OpportunityDetail['execution'] | null;
  loading: boolean;
  error: string | null;
}

export function useOpportunityDetails(opportunityId: string | null) {
  const [state, setState] = useState<OpportunityDetailsState>({
    detail: null,
    risk: null,
    technical: null,
    history: null,
    execution: null,
    loading: false,
    error: null,
  });

  const fetchAll = useCallback(async (id: string) => {
    setState((prev) => ({ ...prev, loading: true, error: null }));

    try {
      const [detail, risk, technical, history, execution] = await Promise.all([
        getOpportunityDetail(id),
        getOpportunityRisk(id),
        getOpportunityTechnical(id),
        getOpportunityHistory(id),
        getOpportunityExecution(id),
      ]);

      setState({
        detail,
        risk,
        technical,
        history,
        execution,
        loading: false,
        error: null,
      });
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : String(e);
      setState((prev) => ({ ...prev, loading: false, error: msg }));
    }
  }, []);

  useEffect(() => {
    if (opportunityId) {
      fetchAll(opportunityId);
    } else {
      setState({ detail: null, risk: null, technical: null, history: null, execution: null, loading: false, error: null });
    }
  }, [opportunityId, fetchAll]);

  return state;
}
```

---

### 8. `frontend/src/opportunities/components/KPIBar/OpportunityKPIBar.tsx`

```tsx
import { memo } from "react";
import { useOpportunitySummary } from "../../hooks/useOpportunitySummary";

function formatPct(v: number | null | undefined): string {
  if (v == null || !isFinite(v)) return "--";
  return `${v.toFixed(1)}%`;
}

function formatEV(v: number | null | undefined): string {
  if (v == null || !isFinite(v)) return "--";
  return v.toFixed(2);
}

const _OpportunityKPIBar = memo(function OpportunityKPIBar() {
  const { summary, loading } = useOpportunitySummary();

  const items = [
    { label: "Total Opportunities", value: loading ? "--" : String(summary?.totalOpportunities ?? "--"), color: "#F8FAFC" },
    { label: "Tradable", value: loading ? "--" : String(summary?.tradable ?? "--"), color: "#22C55E" },
    { label: "Watchlist", value: loading ? "--" : String(summary?.watchlist ?? "--"), color: "#F59E0B" },
    { label: "Avg Confidence", value: loading ? "--" : formatPct(summary?.averageConfidence), color: "#3B82F6" },
    { label: "Avg EV", value: loading ? "--" : formatEV(summary?.averageEV), color: "#A855F7" },
    { label: "Market Bias", value: loading ? "--" : summary?.marketBias ?? "---", color: "#22C55E" },
    { label: "Active Strategies", value: loading ? "--" : (summary?.activeStrategies?.length ?? 0) > 0 ? String(summary!.activeStrategies.length) : "0", color: "#F8FAFC" },
  ];

  return (
    <div style={{ display: "grid", gridTemplateColumns: "repeat(7, 1fr)", gap: 8, padding: "12px 0" }}>
      {items.map((item) => (
        <div
          key={item.label}
          style={{
            background: "#11151C",
            border: "1px solid #262F3D",
            borderRadius: 10,
            padding: "10px 12px",
            display: "flex",
            flexDirection: "column",
            gap: 4,
          }}
        >
          <div style={{ color: "#64748B", fontSize: 9, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em" }}>
            {item.label}
          </div>
          <div style={{ color: item.color, fontSize: 18, fontWeight: 900, lineHeight: 1.1, fontFamily: "'JetBrains Mono', monospace" }}>
            {item.value}
          </div>
        </div>
      ))}
    </div>
  );
});

export default _OpportunityKPIBar;
```

---

### 9. `frontend/src/opportunities/components/Filters/OpportunityFiltersBar.tsx`

```tsx
import { memo, useCallback } from "react";
import type { OpportunityFilters } from "../../types/opportunity";

const INSTRUMENT_OPTIONS = ["Index Options", "Stock Options", "Stocks", "Futures", "ETF"];
const CONFIDENCE_OPTIONS = ["All", "70+", "80+", "90+"];
const EV_OPTIONS = ["All", "Positive", ">5", ">8", ">10"];
const STRATEGY_OPTIONS = ["Momentum", "Breakout", "Reversal", "Gamma", "PCR", "OI Shift", "Trend Following", "Mean Reversion"];
const DIRECTION_OPTIONS = ["Bullish", "Bearish", "Neutral"];
const REGIME_OPTIONS = ["Trending", "Range", "Volatile", "Low Volatility"];

interface Props {
  filters: OpportunityFilters;
  onFilterChange: <K extends keyof OpportunityFilters>(key: K, value: OpportunityFilters[K]) => void;
  onReset: () => void;
}

const _OpportunityFiltersBar = memo(function OpportunityFiltersBar({ filters, onFilterChange, onReset }: Props) {
  const handleMultiToggle = useCallback(
    (key: "instrument" | "strategy" | "direction" | "marketRegime", value: string) => {
      const current = filters[key] as string[];
      const next = current.includes(value) ? current.filter((v) => v !== value) : [...current, value];
      onFilterChange(key, next);
    },
    [filters, onFilterChange]
  );

  const btnStyle = (active: boolean): React.CSSProperties => ({
    background: active ? "#1E293B" : "transparent",
    border: active ? "1px solid #3B82F6" : "1px solid #262F3D",
    color: active ? "#60A5FA" : "#94A3B8",
    borderRadius: 6,
    padding: "4px 8px",
    fontSize: 10,
    fontWeight: 700,
    cursor: "pointer",
    textTransform: "uppercase",
    letterSpacing: "0.04em",
  });

  const selectStyle: React.CSSProperties = {
    background: "#0B1220",
    border: "1px solid #262F3D",
    color: "#F8FAFC",
    borderRadius: 6,
    padding: "4px 8px",
    fontSize: 10,
    fontWeight: 700,
    outline: "none",
  };

  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 12, padding: "12px 16px", marginBottom: 8 }}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 10 }}>
        <div style={{ color: "#F8FAFC", fontSize: 11, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em" }}>
          Filters
        </div>
        <button onClick={onReset} style={{ ...btnStyle(false), fontSize: 9, padding: "3px 10px" }}>
          Reset
        </button>
      </div>

      <div style={{ display: "flex", flexWrap: "wrap", gap: 10, alignItems: "center" }}>
        {/* Instrument */}
        <div style={{ display: "flex", gap: 3, alignItems: "center" }}>
          <span style={{ color: "#64748B", fontSize: 9, fontWeight: 900, textTransform: "uppercase", marginRight: 4 }}>Inst:</span>
          {INSTRUMENT_OPTIONS.map((opt) => (
            <button key={opt} style={btnStyle(filters.instrument.includes(opt))} onClick={() => handleMultiToggle("instrument", opt)}>
              {opt}
            </button>
          ))}
        </div>

        {/* Confidence */}
        <select style={selectStyle} value={filters.confidence} onChange={(e) => onFilterChange("confidence", e.target.value)}>
          {CONFIDENCE_OPTIONS.map((opt) => (
            <option key={opt} value={opt}>{opt === "All" ? "Conf: All" : `Conf: ${opt}`}</option>
          ))}
        </select>

        {/* Expected Value */}
        <select style={selectStyle} value={filters.expectedValue} onChange={(e) => onFilterChange("expectedValue", e.target.value)}>
          {EV_OPTIONS.map((opt) => (
            <option key={opt} value={opt}>{opt === "All" ? "EV: All" : `EV: ${opt}`}</option>
          ))}
        </select>

        {/* Strategy */}
        <div style={{ display: "flex", gap: 3, alignItems: "center", flexWrap: "wrap" }}>
          <span style={{ color: "#64748B", fontSize: 9, fontWeight: 900, textTransform: "uppercase", marginRight: 2 }}>Str:</span>
          {STRATEGY_OPTIONS.slice(0, 4).map((opt) => (
            <button key={opt} style={btnStyle(filters.strategy.includes(opt))} onClick={() => handleMultiToggle("strategy", opt)}>
              {opt}
            </button>
          ))}
        </div>

        {/* Direction */}
        <div style={{ display: "flex", gap: 3, alignItems: "center" }}>
          <span style={{ color: "#64748B", fontSize: 9, fontWeight: 900, textTransform: "uppercase", marginRight: 2 }}>Dir:</span>
          {DIRECTION_OPTIONS.map((opt) => (
            <button key={opt} style={btnStyle(filters.direction.includes(opt))} onClick={() => handleMultiToggle("direction", opt)}>
              {opt}
            </button>
          ))}
        </div>

        {/* Regime */}
        <div style={{ display: "flex", gap: 3, alignItems: "center", flexWrap: "wrap" }}>
          <span style={{ color: "#64748B", fontSize: 9, fontWeight: 900, textTransform: "uppercase", marginRight: 2 }}>Regime:</span>
          {REGIME_OPTIONS.map((opt) => (
            <button key={opt} style={btnStyle(filters.marketRegime.includes(opt))} onClick={() => handleMultiToggle("marketRegime", opt)}>
              {opt}
            </button>
          ))}
        </div>

        {/* Search */}
        <input
          placeholder="Search symbol / sector..."
          value={filters.search}
          onChange={(e) => onFilterChange("search", e.target.value)}
          style={{
            ...selectStyle,
            minWidth: 140,
            fontFamily: "inherit",
          }}
        />
      </div>
    </div>
  );
});

export default _OpportunityFiltersBar;
```

---

### 10. `frontend/src/opportunities/components/OpportunityTable/OpportunityTable.tsx`

```tsx
import { memo, useCallback, useMemo, useRef, useEffect } from "react";
import type { Opportunity, OpportunityFilters } from "../../types/opportunity";
import { useOpportunities } from "../../hooks/useOpportunities";

interface Props {
  filters: OpportunityFilters;
  selectedId: string | null;
  onSelect: (id: string | null) => void;
}

function matchesSearch(o: Opportunity, search: string): boolean {
  if (!search) return true;
  const s = search.toLowerCase();
  return o.symbol.toLowerCase().includes(s) || o.strategy.toLowerCase().includes(s) || o.instrument.toLowerCase().includes(s);
}

function matchesFilters(o: Opportunity, f: OpportunityFilters): boolean {
  if (f.instrument.length > 0 && !f.instrument.includes(o.instrument)) return false;
  if (f.confidence !== "All") {
    const threshold = Number(f.confidence.replace("+", ""));
    if (o.confidence < threshold) return false;
  }
  if (f.expectedValue !== "All") {
    if (f.expectedValue === "Positive" && o.expectedValue <= 0) return false;
    const threshold = Number(f.expectedValue.replace(">", ""));
    if (!isNaN(threshold) && o.expectedValue <= threshold) return false;
  }
  if (f.strategy.length > 0 && !f.strategy.includes(o.strategy)) return false;
  if (f.direction.length > 0 && !f.direction.includes(o.direction)) return false;
  return true;
}

const ACTION_COLORS: Record<string, string> = {
  BUY: "#22C55E",
  SELL: "#EF4444",
  WATCH: "#F59E0B",
  PASS: "#64748B",
};

const RISK_COLORS: Record<string, string> = {
  LOW: "#22C55E",
  MEDIUM: "#F59E0B",
  HIGH: "#EF4444",
};

function fmtPct(v: number): string { return `${v.toFixed(v % 1 === 0 ? 0 : 1)}%`; }
function fmtDec(v: number): string { return v.toFixed(1); }

function pctColor(v: number): string {
  if (v >= 90) return "#22C55E";
  if (v >= 80) return "#3B82F6";
  if (v >= 70) return "#F59E0B";
  return "#EF4444";
}

const _OpportunityTable = memo(function OpportunityTable({ filters, selectedId, onSelect }: Props) {
  const { opportunities, loading } = useOpportunities();
  const selectedRef = useRef<HTMLDivElement | null>(null);

  const filtered = useMemo(() => {
    return opportunities.filter((o) => matchesFilters(o, filters) && matchesSearch(o, filters.search));
  }, [opportunities, filters]);

  useEffect(() => {
    if (selectedRef.current) {
      selectedRef.current.scrollIntoView({ block: "nearest", behavior: "smooth" });
    }
  }, [selectedId]);

  const handleRowClick = useCallback((id: string) => {
    onSelect(selectedId === id ? null : id);
  }, [selectedId, onSelect]);

  if (loading && opportunities.length === 0) {
    return <div style={{ color: "#64748B", fontSize: 12, fontWeight: 700, textAlign: "center", padding: 40 }}>Loading opportunities...</div>;
  }
  if (filtered.length === 0) {
    return <div style={{ color: "#64748B", fontSize: 12, fontWeight: 700, textAlign: "center", padding: 40 }}>No opportunities match the current filters.</div>;
  }

  const headerStyle: React.CSSProperties = {
    position: "sticky", top: 0, zIndex: 2, background: "#0B1220", borderBottom: "1px solid #262F3D",
    padding: "8px 6px", color: "#64748B", fontSize: 9, fontWeight: 900, textTransform: "uppercase",
    letterSpacing: "0.08em", whiteSpace: "nowrap",
  };

  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 12, overflow: "hidden", display: "flex", flexDirection: "column", height: "100%" }}>
      <div style={{ display: "grid", gridTemplateColumns: "32px 80px 72px 64px 80px 72px 72px 68px 68px 56px 64px 64px 60px", ...headerStyle }}>
        <div>#</div><div>Symbol</div><div>Instrument</div><div>Direction</div><div>Strategy</div>
        <div>Prob</div><div>Conf</div><div>EV</div><div>Brain</div><div>Risk</div><div>Liq</div><div>R/R</div><div>Action</div>
      </div>
      <div style={{ flex: 1, overflowY: "auto" }}>
        {filtered.map((o) => {
          const isSelected = selectedId === o.id;
          return (
            <div key={o.id} ref={isSelected ? selectedRef : undefined} onClick={() => handleRowClick(o.id)}
              style={{ display: "grid", gridTemplateColumns: "32px 80px 72px 64px 80px 72px 72px 68px 68px 56px 64px 64px 60px",
                padding: "6px 6px", borderBottom: "1px solid #1E293B", background: isSelected ? "#1E293B" : "transparent",
                cursor: "pointer", fontSize: 11, fontWeight: 700, fontFamily: "'JetBrains Mono', 'Consolas', monospace",
                color: "#E2E8F0", alignItems: "center", transition: "background 0.1s" }}
              onMouseEnter={(e) => { if (!isSelected) e.currentTarget.style.background = "#1A1F2E"; }}
              onMouseLeave={(e) => { if (!isSelected) e.currentTarget.style.background = "transparent"; }}>
              <div style={{ color: "#64748B" }}>{o.rank}</div>
              <div style={{ display: "flex", alignItems: "center", gap: 4 }}>
                {o.badge && <span style={{ fontSize: 7, fontWeight: 900, padding: "1px 3px", borderRadius: 3,
                  background: o.badge === "NEW" ? "#22C55E33" : o.badge === "IMPROVING" ? "#3B82F633" : o.badge === "EXECUTING" ? "#F59E0B33" : "#EF444433",
                  color: o.badge === "NEW" ? "#22C55E" : o.badge === "IMPROVING" ? "#3B82F6" : o.badge === "EXECUTING" ? "#F59E0B" : "#EF4444" }}>{o.badge}</span>}
                {o.symbol}
              </div>
              <div>{o.instrument}</div>
              <div style={{ color: o.direction === "Bullish" ? "#22C55E" : o.direction === "Bearish" ? "#EF4444" : "#94A3B8" }}>{o.direction}</div>
              <div style={{ color: "#94A3B8", fontSize: 10 }}>{o.strategy}</div>
              <div style={{ color: pctColor(o.probability) }}>{fmtPct(o.probability)}</div>
              <div style={{ color: pctColor(o.confidence) }}>{fmtPct(o.confidence)}</div>
              <div style={{ color: o.expectedValue >= 8 ? "#22C55E" : o.expectedValue >= 5 ? "#3B82F6" : o.expectedValue > 0 ? "#F59E0B" : "#EF4444" }}>{fmtDec(o.expectedValue)}</div>
              <div style={{ color: pctColor(o.brainScore) }}>{fmtPct(o.brainScore)}</div>
              <div style={{ color: RISK_COLORS[o.risk] }}>{o.risk}</div>
              <div>{fmtDec(o.liquidity)}</div>
              <div style={{ color: o.rewardRisk >= 3 ? "#22C55E" : o.rewardRisk >= 2 ? "#F59E0B" : "#EF4444" }}>{fmtDec(o.rewardRisk)}</div>
              <div style={{ color: ACTION_COLORS[o.action] ?? "#94A3B8", fontWeight: 900 }}>{o.action}</div>
            </div>
          );
        })}
      </div>
    </div>
  );
});

export default _OpportunityTable;
```

---

### 11. `frontend/src/opportunities/components/OpportunityDrawer/OpportunityDrawer.tsx`

```tsx
import { memo } from "react";
import { useOpportunityDetails } from "../../hooks/useOpportunityDetails";
import AIExplanation from "../AIExplanation/AIExplanation";
import RiskMetrics from "../RiskMetrics/RiskMetrics";
import TechnicalSnapshot from "../TechnicalSnapshot/TechnicalSnapshot";
import SupportingSignals from "../SupportingSignals/SupportingSignals";
import ContradictingSignals from "../ContradictingSignals/ContradictingSignals";
import HistoricalPerformance from "../HistoricalPerformance/HistoricalPerformance";
import ExecutionReadiness from "../ExecutionReadiness/ExecutionReadiness";

interface Props { opportunityId: string | null; onClose: () => void; }

function fmtMoney(v: number | null | undefined): string {
  if (v == null || !isFinite(v)) return "--";
  return `₹${v.toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;
}
function fmtPct(v: number | null | undefined): string {
  if (v == null || !isFinite(v)) return "--";
  return `${v.toFixed(1)}%`;
}

const _OpportunityDrawer = memo(function OpportunityDrawer({ opportunityId, onClose }: Props) {
  const { detail, risk, technical, history, execution, loading, error } = useOpportunityDetails(opportunityId);
  if (!opportunityId) return null;

  return (
    <div style={{ width: 420, minWidth: 420, background: "#0B1220", borderLeft: "1px solid #262F3D", overflowY: "auto", display: "flex", flexDirection: "column" }}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", padding: "12px 14px", borderBottom: "1px solid #262F3D", flexShrink: 0 }}>
        <div style={{ color: "#F8FAFC", fontSize: 13, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em" }}>Opportunity Details</div>
        <button onClick={onClose} style={{ background: "transparent", border: "1px solid #262F3D", color: "#94A3B8", borderRadius: 6, padding: "4px 10px", cursor: "pointer", fontSize: 10, fontWeight: 700 }}>× Close</button>
      </div>

      {loading && <div style={{ padding: 30, color: "#64748B", fontSize: 12, textAlign: "center" }}>Loading details...</div>}
      {error && <div style={{ padding: 30, color: "#EF4444", fontSize: 12, textAlign: "center" }}>{error}</div>}

      {!loading && !error && detail && (
        <div style={{ padding: "10px 14px", display: "flex", flexDirection: "column", gap: 12 }}>
          <Section title="Opportunity Summary">
            <Row label="Symbol" value={detail.summary.symbol} />
            <Row label="Instrument" value={detail.summary.instrument} />
            <Row label="Expiry" value={detail.summary.expiry} />
            <Row label="Current Price" value={fmtMoney(detail.summary.currentPrice)} />
            <Row
