# Opportunities Page — Complete File Reference

## Overview

This document contains ALL files related to the Opportunities page across the frontend and backend. The Opportunities page is a dedicated trading page that displays ranked opportunities from the scanner pipeline, with a KPI bar, filterable table, and a detail drawer showing AI explanation, risk metrics, technical snapshot, supporting/contradicting signals, historical performance, and execution readiness.

---

## File Inventory

### Frontend — Opportunities Page (`frontend/src/opportunities/`)

| # | File | Purpose |
|---|---|---|
| 1 | `OpportunitiesPage.tsx` | Main page container |
| 2 | `types/opportunity.ts` | TypeScript types (Opportunity, Summary, Detail, Filters) |
| 3 | `services/opportunityApi.ts` | API service (7 endpoints) |
| 4 | `hooks/useOpportunities.ts` | List hook |
| 5 | `hooks/useOpportunitySummary.ts` | Summary hook |
| 6 | `hooks/useOpportunityFilters.ts` | Filter state hook |
| 7 | `hooks/useOpportunityDetails.ts` | Detail drawer hook (5 parallel fetches) |
| 8 | `components/OpportunityTable/OpportunityTable.tsx` | Ranked table |
| 9 | `components/OpportunityDrawer/OpportunityDrawer.tsx` | Detail drawer |
| 10 | `components/KPIBar/OpportunityKPIBar.tsx` | KPI strip |
| 11 | `components/Filters/OpportunityFiltersBar.tsx` | Filter bar |
| 12 | `components/AIExplanation/AIExplanation.tsx` | AI explanation section |
| 13 | `components/RiskMetrics/RiskMetrics.tsx` | Risk metrics section |
| 14 | `components/TechnicalSnapshot/TechnicalSnapshot.tsx` | Technical snapshot section |
| 15 | `components/SupportingSignals/SupportingSignals.tsx` | Supporting signals section |
| 16 | `components/ContradictingSignals/ContradictingSignals.tsx` | Contradicting signals section |
| 17 | `components/HistoricalPerformance/HistoricalPerformance.tsx` | Historical performance section |
| 18 | `components/ExecutionReadiness/ExecutionReadiness.tsx` | Execution readiness section |

### Frontend — Trading Cockpit Widget (`frontend/src/trading_cockpit/`)

| # | File | Purpose |
|---|---|---|
| 19 | `hooks/useOpportunityQueue.ts` | Opportunity Queue hook (WebSocket) |
| 20 | `components/Opportunities/OpportunityQueue.tsx` | Opportunity Queue widget |

### Backend

| # | File | Purpose |
|---|---|---|
| 21 | `backend_v2/layer19_capital/opportunity_allocator.py` | Capital allocation prioritization |

---

## 1. `frontend/src/opportunities/OpportunitiesPage.tsx`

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

## 2. `frontend/src/opportunities/types/opportunity.ts`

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

## 3. `frontend/src/opportunities/services/opportunityApi.ts`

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

## 4. `frontend/src/opportunities/hooks/useOpportunities.ts`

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

## 5. `frontend/src/opportunities/hooks/useOpportunitySummary.ts`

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

## 6. `frontend/src/opportunities/hooks/useOpportunityFilters.ts`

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

## 7. `frontend/src/opportunities/hooks/useOpportunityDetails.ts`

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

## 8. `frontend/src/opportunities/components/OpportunityTable/OpportunityTable.tsx`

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

function fmtPct(v: number): string {
  return `${v.toFixed(v % 1 === 0 ? 0 : 1)}%`;
}

function fmtDec(v: number): string {
  return v.toFixed(1);
}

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

  // Auto-scroll to selected row
  useEffect(() => {
    if (selectedRef.current) {
      selectedRef.current.scrollIntoView({ block: "nearest", behavior: "smooth" });
    }
  }, [selectedId]);

  const handleRowClick = useCallback(
    (id: string) => {
      onSelect(selectedId === id ? null : id);
    },
    [selectedId, onSelect]
  );

  if (loading && opportunities.length === 0) {
    return (
      <div style={{ color: "#64748B", fontSize: 12, fontWeight: 700, textAlign: "center", padding: 40 }}>
        Loading opportunities...
      </div>
    );
  }

  if (filtered.length === 0) {
    return (
      <div style={{ color: "#64748B", fontSize: 12, fontWeight: 700, textAlign: "center", padding: 40 }}>
        No opportunities match the current filters.
      </div>
    );
  }

  const headerStyle: React.CSSProperties = {
    position: "sticky",
    top: 0,
    zIndex: 2,
    background: "#0B1220",
    borderBottom: "1px solid #262F3D",
    padding: "8px 6px",
    color: "#64748B",
    fontSize: 9,
    fontWeight: 900,
    textTransform: "uppercase",
    letterSpacing: "0.08em",
    whiteSpace: "nowrap",
  };

  return (
    <div
      style={{
        background: "#11151C",
        border: "1px solid #262F3D",
        borderRadius: 12,
        overflow: "hidden",
        display: "flex",
        flexDirection: "column",
        height: "100%",
      }}
    >
      {/* Header row */}
      <div style={{ display: "grid", gridTemplateColumns: "32px 80px 72px 64px 80px 72px 72px 68px 68px 56px 64px 64px 60px", ...headerStyle }}>
        <div>#</div>
        <div>Symbol</div>
        <div>Instrument</div>
        <div>Direction</div>
        <div>Strategy</div>
        <div>Prob</div>
        <div>Conf</div>
        <div>EV</div>
        <div>Brain</div>
        <div>Risk</div>
        <div>Liq</div>
        <div>R/R</div>
        <div>Action</div>
      </div>

      {/* Rows */}
      <div style={{ flex: 1, overflowY: "auto" }}>
        {filtered.map((o) => {
          const isSelected = selectedId === o.id;
          return (
            <div
              key={o.id}
              ref={isSelected ? selectedRef : undefined}
              onClick={() => handleRowClick(o.id)}
              style={{
                display: "grid",
                gridTemplateColumns: "32px 80px 72px 64px 80px 72px 72px 68px 68px 56px 64px 64px 60px",
                padding: "6px 6px",
                borderBottom: "1px solid #1E293B",
                background: isSelected ? "#1E293B" : "transparent",
                cursor: "pointer",
                fontSize: 11,
                fontWeight: 700,
                fontFamily: "'JetBrains Mono', 'Consolas', monospace",
                color: "#E2E8F0",
                alignItems: "center",
                transition: "background 0.1s",
              }}
              onMouseEnter={(e) => { if (!isSelected) e.currentTarget.style.background = "#1A1F2E"; }}
              onMouseLeave={(e) => { if (!isSelected) e.currentTarget.style.background = "transparent"; }}
            >
              <div style={{ color: "#64748B" }}>{o.rank}</div>
              <div style={{ display: "flex", alignItems: "center", gap: 4 }}>
                {o.badge && (
                  <span
                    style={{
                      fontSize: 7,
                      fontWeight: 900,
                      padding: "1px 3px",
                      borderRadius: 3,
                      background: o.badge === "NEW" ? "#22C55E33" : o.badge === "IMPROVING" ? "#3B82F633" : o.badge === "EXECUTING" ? "#F59E0B33" : "#EF444433",
                      color: o.badge === "NEW" ? "#22C55E" : o.badge === "IMPROVING" ? "#3B82F6" : o.badge === "EXECUTING" ? "#F59E0B" : "#EF4444",
                    }}
                  >
                    {o.badge}
                  </span>
                )}
                {o.symbol}
              </div>
              <div>{o.instrument}</div>
              <div style={{ color: o.direction === "Bullish" ? "#22C55E" : o.direction === "Bearish" ? "#EF4444" : "#94A3B8" }}>
                {o.direction}
              </div>
              <div style={{ color: "#94A3B8", fontSize: 10 }}>{o.strategy}</div>
              <div style={{ color: pctColor(o.probability) }}>{fmtPct(o.probability)}</div>
              <div style={{ color: pctColor(o.confidence) }}>{fmtPct(o.confidence)}</div>
              <div style={{ color: o.expectedValue >= 8 ? "#22C55E" : o.expectedValue >= 5 ? "#3B82F6" : o.expectedValue > 0 ? "#F59E0B" : "#EF4444" }}>
                {fmtDec(o.expectedValue)}
              </div>
              <div style={{ color: pctColor(o.brainScore) }}>{fmtPct(o.brainScore)}</div>
              <div style={{ color: RISK_COLORS[o.risk] }}>{o.risk}</div>
              <div>{fmtDec(o.liquidity)}</div>
              <div style={{ color: o.rewardRisk >= 3 ? "#22C55E" : o.rewardRisk >= 2 ? "#F59E0B" : "#EF4444" }}>
                {fmtDec(o.rewardRisk)}
              </div>
              <div
                style={{
                  color: ACTION_COLORS[o.action] ?? "#94A3B8",
                  fontWeight: 900,
                }}
              >
                {o.action}
              </div>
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

## 9. `frontend/src/opportunities/components/OpportunityDrawer/OpportunityDrawer.tsx`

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

interface Props {
  opportunityId: string | null;
  onClose: () => void;
}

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
    <div
      style={{
        width: 420,
        minWidth: 420,
        background: "#0B1220",
        borderLeft: "1px solid #262F3D",
        overflowY: "auto",
        display: "flex",
        flexDirection: "column",
      }}
    >
      {/* Header */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          padding: "12px 14px",
          borderBottom: "1px solid #262F3D",
          flexShrink: 0,
        }}
      >
        <div style={{ color: "#F8FAFC", fontSize: 13, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em" }}>
          Opportunity Details
        </div>
        <button
          onClick={onClose}
          style={{
            background: "transparent",
            border: "1px solid #262F3D",
            color: "#94A3B8",
            borderRadius: 6,
            padding: "4px 10px",
            cursor: "pointer",
            fontSize: 10,
            fontWeight: 700,
          }}
        >
          × Close
        </button>
      </div>

      {loading && (
        <div style={{ padding: 30, color: "#64748B", fontSize: 12, textAlign: "center" }}>
          Loading details...
        </div>
      )}

      {error && (
        <div style={{ padding: 30, color: "#EF4444", fontSize: 12, textAlign: "center" }}>
          {error}
        </div>
      )}

      {!loading && !error && detail && (
        <div style={{ padding: "10px 14px", display: "flex", flexDirection: "column", gap: 12 }}>
          {/* Section A — Summary */}
          <Section title="Opportunity Summary">
            <Row label="Symbol" value={detail.summary.symbol} />
            <Row label="Instrument" value={detail.summary.instrument} />
            <Row label="Expiry" value={detail.summary.expiry} />
            <Row label="Current Price" value={fmtMoney(detail.summary.currentPrice)} />
            <Row label="Direction" value={detail.summary.direction} valueColor={detail.summary.direction === "Bullish" ? "#22C55E" : detail.summary.direction === "Bearish" ? "#EF4444" : "#94A3B8"} />
            <Row label="Strategy" value={detail.summary.strategy} />
            <Row label="Rank" value={`#${detail.summary.rank}`} />
            <Row label="Recommendation" value={detail.summary.recommendation} valueColor={detail.summary.recommendation === "BUY" ? "#22C55E" : detail.summary.recommendation === "SELL" ? "#EF4444" : "#F59E0B"} />
            <Row label="Confidence" value={fmtPct(detail.summary.confidence)} valueColor={detail.summary.confidence >= 90 ? "#22C55E" : detail.summary.confidence >= 80 ? "#3B82F6" : "#F59E0B"} />
            <Row label="Expected Value" value={fmtPct(detail.summary.expectedValue)} />
          </Section>

          {/* Section B — AI Explanation */}
          <Section title="AI Explanation">
            <AIExplanation explanation={detail.aiExplanation} />
          </Section>

          {/* Section C — Risk Metrics */}
          {risk && (
            <Section title="Risk Metrics">
              <RiskMetrics risk={risk} />
            </Section>
          )}

          {/* Section D — Technical Snapshot */}
          {technical && (
            <Section title="Technical Snapshot">
              <TechnicalSnapshot technical={technical} />
            </Section>
          )}

          {/* Section E — Supporting Signals */}
          <Section title="Supporting Signals">
            <SupportingSignals signals={detail.supportingSignals} />
          </Section>

          {/* Section F — Contradicting Signals */}
          {detail.contradictingSignals && (
            <Section title="Contradicting Signals">
              <ContradictingSignals signals={detail.contradictingSignals} />
            </Section>
          )}

          {/* Section G — Historical Performance */}
          {history && (
            <Section title="Historical Performance">
              <HistoricalPerformance history={history} />
            </Section>
          )}

          {/* Section H — Execution Readiness */}
          {execution && (
            <Section title="Execution Readiness">
              <ExecutionReadiness execution={execution} />
            </Section>
          )}
        </div>
      )}

      {!loading && !error && !detail && (
        <div style={{ padding: 30, color: "#64748B", fontSize: 12, textAlign: "center" }}>
          Select an opportunity to view details.
        </div>
      )}
    </div>
  );
});

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div
      style={{
        background: "#11151C",
        border: "1px solid #262F3D",
        borderRadius: 10,
        padding: "10px 12px",
      }}
    >
      <div
        style={{
          color: "#F8FAFC",
          fontSize: 10,
          fontWeight: 900,
          textTransform: "uppercase",
          letterSpacing: "0.08em",
          marginBottom: 8,
        }}
      >
        {title}
      </div>
      {children}
    </div>
  );
}

function Row({ label, value, valueColor }: { label: string; value: string; valueColor?: string }) {
  return (
    <div
      style={{
        display: "flex",
        justifyContent: "space-between",
        alignItems: "center",
        padding: "3px 0",
        borderBottom: "1px solid #1E293B",
      }}
    >
      <span style={{ color: "#64748B", fontSize: 10, fontWeight: 700 }}>{label}</span>
      <span style={{ color: valueColor ?? "#E2E8F0", fontSize: 11, fontWeight: 900, fontFamily: "'JetBrains Mono', monospace" }}>
        {value}
      </span>
    </div>
  );
}

export default _OpportunityDrawer;
```

---

## 10. `frontend/src/opportunities/components/KPIBar/OpportunityKPIBar.tsx`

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

## 11. `frontend/src/opportunities/components/Filters/OpportunityFiltersBar.tsx`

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

## 12. `frontend/src/opportunities/components/AIExplanation/AIExplanation.tsx`

```tsx
import { memo } from "react";
import type { OpportunityDetail } from "../../types/opportunity";

interface Props {
  explanation: OpportunityDetail["aiExplanation"];
}

const _AIExplanation = memo(function AIExplanation({ explanation }: Props) {
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
      <Row label="Market Regime" value={explanation.marketRegime} valueColor={explanation.marketRegime === "Trending" ? "#22C55E" : explanation.marketRegime === "Volatile" ? "#F59E0B" : "#3B82F6"} />
      <Row label="Pattern" value={explanation.pattern} />
      <Row label="Flow" value={explanation.flow} valueColor={explanation.flow === "Positive" ? "#22C55E" : explanation.flow === "Negative" ? "#EF4444" : "#94A3B8"} />
      <Row label="Gamma" value={explanation.gamma} />
      <Row label="OI Shift" value={explanation.oiShift} valueColor={explanation.oiShift === "Bullish" ? "#22C55E" : explanation.oiShift === "Bearish" ? "#EF4444" : "#94A3B8"} />
      <Row label="Momentum" value={explanation.momentum} valueColor={explanation.momentum === "Strong" ? "#22C55E" : explanation.momentum === "Weak" ? "#EF4444" : "#3B82F6"} />
      <Row label="Volume" value={explanation.volume} />
      <Row label="PCR" value={explanation.pcr} />
      <Row label="Liquidity" value={explanation.liquidity} valueColor={explanation.liquidity === "High" ? "#22C55E" : explanation.liquidity === "Low" ? "#EF4444" : "#F59E0B"} />
      <Row label="Confidence" value={`${explanation.confidence.toFixed(1)}%`} valueColor={explanation.confidence >= 90 ? "#22C55E" : explanation.confidence >= 80 ? "#3B82F6" : "#F59E0B"} />

      {explanation.supportingFactors.length > 0 && (
        <div style={{ marginTop: 4 }}>
          <div style={{ color: "#64748B", fontSize: 9, fontWeight: 900, textTransform: "uppercase", marginBottom: 4 }}>
            Supporting Factors
          </div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
            {explanation.supportingFactors.map((factor) => (
              <span
                key={factor}
                style={{
                  background: "#22C55E1A",
                  border: "1px solid #22C55E33",
                  borderRadius: 4,
                  padding: "2px 6px",
                  color: "#22C55E",
                  fontSize: 9,
                  fontWeight: 700,
                }}
              >
                {factor}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
});

function Row({ label, value, valueColor }: { label: string; value: string; valueColor?: string }) {
  return (
    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "2px 0", borderBottom: "1px solid #1E293B" }}>
      <span style={{ color: "#64748B", fontSize: 10, fontWeight: 700 }}>{label}</span>
      <span style={{ color: valueColor ?? "#E2E8F0", fontSize: 11, fontWeight: 900, fontFamily: "'JetBrains Mono', monospace" }}>{value}</span>
    </div>
  );
}

export default _AIExplanation;
```

---

## 13. `frontend/src/opportunities/components/RiskMetrics/RiskMetrics.tsx`

```tsx
import { memo } from "react";
import type { OpportunityDetail } from "../../types/opportunity";

interface Props {
  risk: OpportunityDetail["risk"];
}

function fmtMoney(v: number | null | undefined): string {
  if (v == null || !isFinite(v)) return "--";
  return `₹${v.toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;
}

const _RiskMetrics = memo(function RiskMetrics({ risk }: Props) {
  return (
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4 }}>
      <Row label="Entry" value={fmtMoney(risk.entry)} />
      <Row label="Stop Loss" value={fmtMoney(risk.stopLoss)} valueColor="#EF4444" />
      <Row label="Target 1" value={fmtMoney(risk.target1)} valueColor="#22C55E" />
      <Row label="Target 2" value={fmtMoney(risk.target2)} valueColor="#22C55E" />
      <Row label="Target 3" value={fmtMoney(risk.target3)} valueColor="#22C55E" />
      <Row label="Risk" value={fmtMoney(risk.risk)} valueColor="#EF4444" />
      <Row label="Reward" value={fmtMoney(risk.reward)} valueColor="#22C55E" />
      <Row label="Reward/Risk" value={risk.rewardRisk.toFixed(2)} valueColor={risk.rewardRisk >= 3 ? "#22C55E" : risk.rewardRisk >= 2 ? "#F59E0B" : "#EF4444"} />
      <Row label="Kelly %" value={`${risk.kellyPercent.toFixed(1)}%`} />
      <Row label="Suggested Capital" value={fmtMoney(risk.suggestedCapital)} />
      <Row label="Holding Time" value={risk.holdingTime} style={{ gridColumn: "1 / -1" }} />
    </div>
  );
});

function Row({ label, value, valueColor, style }: { label: string; value: string; valueColor?: string; style?: React.CSSProperties }) {
  return (
    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "2px 0", borderBottom: "1px solid #1E293B", ...style }}>
      <span style={{ color: "#64748B", fontSize: 10, fontWeight: 700 }}>{label}</span>
      <span style={{ color: valueColor ?? "#E2E8F0", fontSize: 11, fontWeight: 900 }}>{value}</span>
    </div>
  );
}

export default _RiskMetrics;
```

---

## 14. `frontend/src/opportunities/components/TechnicalSnapshot/TechnicalSnapshot.tsx`

```tsx
import { memo } from "react";
import type { OpportunityDetail } from "../../types/opportunity";

interface Props {
  technical: OpportunityDetail["technical"];
}

const _TechnicalSnapshot = memo(function TechnicalSnapshot({ technical }: Props) {
  return (
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4 }}>
      <Row label="Current Trend" value={technical.currentTrend} valueColor={technical.currentTrend === "Bullish" ? "#22C55E" : technical.currentTrend === "Bearish" ? "#EF4444" : "#94A3B8"} />
      <Row label="VWAP" value={technical.vwap.toFixed(2)} />
      <Row label="EMA Alignment" value={technical.emaAlignment} valueColor={technical.emaAlignment === "Bullish" ? "#22C55E" : technical.emaAlignment === "Bearish" ? "#EF4444" : "#94A3B8"} />
      <Row label="RSI" value={technical.rsi.toFixed(1)} valueColor={technical.rsi > 70 ? "#EF4444" : technical.rsi < 30 ? "#22C55E" : "#3B82F6"} />
      <Row label="ATR" value={technical.atr.toFixed(2)} />
      <Row label="IV Rank" value={`${technical.ivRank.toFixed(1)}%`} valueColor={technical.ivRank > 70 ? "#EF4444" : technical.ivRank < 30 ? "#22C55E" : "#3B82F6"} />
      <Row label="PCR" value={technical.pcr.toFixed(2)} />
      <Row label="Max Pain" value={technical.maxPain.toLocaleString()} />
      <Row label="OI Concentration" value={`${technical.oiConcentration.toFixed(1)}%`} style={{ gridColumn: "1 / -1" }} />
    </div>
  );
});

function Row({ label, value, valueColor, style }: { label: string; value: string; valueColor?: string; style?: React.CSSProperties }) {
  return (
    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "2px 0", borderBottom: "1px solid #1E293B", ...style }}>
      <span style={{ color: "#64748B", fontSize: 10, fontWeight: 700 }}>{label}</span>
      <span style={{ color: valueColor ?? "#E2E8F0", fontSize: 11, fontWeight: 900 }}>{value}</span>
    </div>
  );
}

export default _TechnicalSnapshot;
```

---

## 15. `frontend/src/opportunities/components/SupportingSignals/SupportingSignals.tsx`

```tsx
import { memo } from "react";
import type { OpportunityDetail } from "../../types/opportunity";

interface Props {
  signals: OpportunityDetail["supportingSignals"];
}

const _SupportingSignals = memo(function SupportingSignals({ signals }: Props) {
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
      <Row label="Scanner Agreement" value={`${signals.scannerAgreement.toFixed(1)}%`} valueColor={signals.scannerAgreement >= 90 ? "#22C55E" : signals.scannerAgreement >= 80 ? "#3B82F6" : "#F59E0B"} />
      <Row label="Brain Score" value={`${signals.brainScore.toFixed(1)}%`} valueColor={signals.brainScore >= 90 ? "#22C55E" : signals.brainScore >= 80 ? "#3B82F6" : "#F59E0B"} />
      <Row label="Probability" value={`${signals.probability.toFixed(1)}%`} valueColor={signals.probability >= 90 ? "#22C55E" : signals.probability >= 80 ? "#3B82F6" : "#F59E0B"} />
      <Row label="Feature Count" value={String(signals.featureCount)} />
      <Row label="Pattern Match" value={signals.patternMatch} />

      {signals.confidenceDrivers.length > 0 && (
        <div style={{ marginTop: 4 }}>
          <div style={{ color: "#64748B", fontSize: 9, fontWeight: 900, textTransform: "uppercase", marginBottom: 4 }}>
            Confidence Drivers
          </div>
          {signals.confidenceDrivers.map((cd) => (
            <Row key={cd.driver} label={cd.driver} value={cd.value} />
          ))}
        </div>
      )}
    </div>
  );
});

function Row({ label, value, valueColor }: { label: string; value: string; valueColor?: string }) {
  return (
    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "2px 0", borderBottom: "1px solid #1E293B" }}>
      <span style={{ color: "#64748B", fontSize: 10, fontWeight: 700 }}>{label}</span>
      <span style={{ color: valueColor ?? "#E2E8F0", fontSize: 11, fontWeight: 900 }}>{value}</span>
    </div>
  );
}

export default _SupportingSignals;
```

---

## 16. `frontend/src/opportunities/components/ContradictingSignals/ContradictingSignals.tsx`

```tsx
import { memo } from "react";
import type { OpportunityDetail } from "../../types/opportunity";

interface Props {
  signals: OpportunityDetail["contradictingSignals"];
}

const _ContradictingSignals = memo(function ContradictingSignals({ signals }: Props) {
  const items = [
    { label: "High IV", active: signals.highIv },
    { label: "Weak Breadth", active: signals.weakBreadth },
    { label: "Resistance", active: signals.resistance },
    { label: "Low Liquidity", active: signals.lowLiquidity },
    { label: "Negative Divergence", active: signals.negativeDivergence },
  ];

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4 }}>
        {items.map((item) => (
          <div
            key={item.label}
            style={{
              display: "flex",
              alignItems: "center",
              gap: 6,
              padding: "4px 8px",
              background: item.active ? "#EF44441A" : "transparent",
              border: `1px solid ${item.active ? "#EF444433" : "#1E293B"}`,
              borderRadius: 6,
            }}
          >
            <div
              style={{
                width: 6,
                height: 6,
                borderRadius: "50%",
                background: item.active ? "#EF4444" : "#1E293B",
              }}
            />
            <span style={{ color: item.active ? "#EF4444" : "#64748B", fontSize: 10, fontWeight: 700 }}>
              {item.label}
            </span>
          </div>
        ))}
      </div>

      {signals.explanation && (
        <div
          style={{
            background: "#050A14",
            border: "1px solid #1E293B",
            borderRadius: 8,
            padding: "8px 10px",
            color: "#94A3B8",
            fontSize: 10,
            fontWeight: 600,
            lineHeight: 1.4,
          }}
        >
          {signals.explanation}
        </div>
      )}
    </div>
  );
});

export default _ContradictingSignals;
```

---

## 17. `frontend/src/opportunities/components/HistoricalPerformance/HistoricalPerformance.tsx`

```tsx
import { memo } from "react";
import type { OpportunityDetail } from "../../types/opportunity";

interface Props {
  history: OpportunityDetail["history"];
}

function fmtMoney(v: number | null | undefined): string {
  if (v == null || !isFinite(v)) return "--";
  return `₹${v.toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;
}

function fmtPct(v: number | null | undefined): string {
  if (v == null || !isFinite(v)) return "--";
  return `${v.toFixed(1)}%`;
}

const _HistoricalPerformance = memo(function HistoricalPerformance({ history }: Props) {
  return (
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4 }}>
      <Row label="Past Similar Setups" value={String(history.pastSimilarSetups)} />
      <Row label="Win Rate" value={fmtPct(history.winRate)} valueColor={history.winRate >= 70 ? "#22C55E" : history.winRate >= 50 ? "#F59E0B" : "#EF4444"} />
      <Row label="Average Win" value={fmtMoney(history.averageWin)} valueColor="#22C55E" />
      <Row label="Average Loss" value={fmtMoney(history.averageLoss)} valueColor="#EF4444" />
      <Row label="Max Drawdown" value={fmtPct(history.maxDrawdown)} valueColor="#EF4444" />
      <Row label="Profit Factor" value={history.profitFactor.toFixed(2)} valueColor={history.profitFactor >= 2 ? "#22C55E" : history.profitFactor >= 1.5 ? "#F59E0B" : "#EF4444"} />
      <Row label="Sharpe" value={history.sharpe.toFixed(2)} valueColor={history.sharpe >= 2 ? "#22C55E" : history.sharpe >= 1 ? "#F59E0B" : "#EF4444"} />
      <Row label="Number of Trades" value={String(history.numberOfTrades)} />
    </div>
  );
});

function Row({ label, value, valueColor }: { label: string; value: string; valueColor?: string }) {
  return (
    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "2px 0", borderBottom: "1px solid #1E293B" }}>
      <span style={{ color: "#64748B", fontSize: 10, fontWeight: 700 }}>{label}</span>
      <span style={{ color: valueColor ?? "#E2E8F0", fontSize: 11, fontWeight: 900 }}>{value}</span>
    </div>
  );
}

export default _HistoricalPerformance;
```

---

## 18. `frontend/src/opportunities/components/ExecutionReadiness/ExecutionReadiness.tsx`

```tsx
import { memo } from "react";
import type { OpportunityDetail } from "../../types/opportunity";

interface Props {
  execution: OpportunityDetail["execution"];
}

const _ExecutionReadiness = memo(function ExecutionReadiness({ execution }: Props) {
  const statusItems = [
    { label: "Broker Ready", ok: execution.brokerReady },
    { label: "Risk Approved", ok: execution.riskApproved },
    { label: "Margin Available", ok: execution.marginAvailable },
  ];

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 6 }}>
        {statusItems.map((item) => (
          <div
            key={item.label}
            style={{
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
              gap: 4,
              padding: "8px 6px",
              background: item.ok ? "#22C55E1A" : "#EF44441A",
              border: `1px solid ${item.ok ? "#22C55E33" : "#EF444433"}`,
              borderRadius: 8,
            }}
          >
            <div
              style={{
                width: 8,
                height: 8,
                borderRadius: "50%",
                background: item.ok ? "#22C55E" : "#EF4444",
              }}
            />
            <span style={{ color: item.ok ? "#22C55E" : "#EF4444", fontSize: 9, fontWeight: 900, textTransform: "uppercase" }}>
              {item.label}
            </span>
          </div>
        ))}
      </div>

      <div style={{ borderTop: "1px solid #1E293B", paddingTop: 6, marginTop: 4 }}>
        <Row label="Order Type" value={execution.orderType} />
        <Row label="Position Size" value={String(execution.positionSize)} />
        <Row label="Execution Status" value={execution.executionStatus} valueColor={execution.executionStatus === "Ready" ? "#22C55E" : execution.executionStatus === "Pending" ? "#F59E0B" : execution.executionStatus === "Failed" ? "#EF4444" : "#94A3B8"} />
      </div>
    </div>
  );
});

function Row({ label, value, valueColor }: { label: string; value: string; valueColor?: string }) {
  return (
    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "2px 0", borderBottom: "1px solid #1E293B" }}>
      <span style={{ color: "#64748B", fontSize: 10, fontWeight: 700 }}>{label}</span>
      <span style={{ color: valueColor ?? "#E2E8F0", fontSize: 11, fontWeight: 900 }}>{value}</span>
    </div>
  );
}

export default _ExecutionReadiness;
```

---

## 19. `frontend/src/trading_cockpit/hooks/useOpportunityQueue.ts`

```ts
/**
 * ================================================================
 * useOpportunityQueue — Opportunity Queue hook
 * ================================================================
 *
 * Provides candidates waiting for execution.
 * Sources data from the WebSocket stream (useTradingCockpitStream).
 *
 * Independent refresh via DashboardRefreshManager.
 * Never blocks other widgets.
 * ================================================================
 */

import { useMemo } from 'react';
import { useTradingCockpitStream } from '../../dashboard_v2/Hooks/useTradingCockpitStream';
import type { OpportunityItem } from '../types/scanner';
import { timeOf } from '../../dashboard_v2/Hooks/useTradingCockpitStream';

export function useOpportunityQueue(): {
  opportunities: OpportunityItem[];
  loading: boolean;
  error: string | null;
} {
  const snapshot = useTradingCockpitStream();

  const opportunities = useMemo<OpportunityItem[]>(() => {
    return snapshot.trades
      .filter((t) => t.status === 'Running')
      .slice(0, 10)
      .map((t) => ({
        symbol: t.symbol,
        type: t.side,
        probability: parseInt(t.steps[0]?.value) || 0,
        time: t.time,
        countdown: 0,
        state: t.status === 'Running' ? 'EXECUTING' : t.status === 'Rejected' ? 'EXPIRED' : 'READY',
        reason: t.steps[0]?.metric || 'Awaiting execution',
      }));
  }, [snapshot.trades]);

  return {
    opportunities,
    loading: !snapshot.connected,
    error: null,
  };
}

export { timeOf };
```

---

## 20. `frontend/src/trading_cockpit/components/Opportunities/OpportunityQueue.tsx`

```tsx
/**
 * OpportunityQueue — Shows candidates waiting for execution.
 *
 * States: Waiting | Risk Review | Ready | Executing | Monitoring | Expired
 * Uses shared widget infrastructure: WidgetContainer, WidgetBody, ConnectionStateOverlay.
 * No hardcoded defaults.
 */

import React from 'react';
import { useOpportunityQueue } from '../../hooks/useOpportunityQueue';
import { WidgetContainer, WidgetBody, ConnectionStateOverlay } from '../../../shared/components/widget';

// ---------- State color helper ----------

function stateColor(state: string): string {
  switch (state) {
    case 'READY': return '#22C55E';
    case 'EXECUTING': return '#3B82F6';
    case 'RISK_REVIEW': return '#F59E0B';
    case 'WAITING': return '#94A3B8';
    case 'MONITORING': return '#A855F7';
    case 'EXPIRED': return '#EF4444';
    default: return '#94A3B8';
  }
}

// ---------- Empty state (memoized) ----------

const EMPTY_STATE: React.ReactNode = React.createElement('div', { style: { flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#64748B', fontSize: 11, fontWeight: 700 } }, 'No pending opportunities');

// ---------- Pending badge renderer ----------

function PendingBadge(props: { count: number }): React.ReactElement {
  return React.createElement('div', { style: { color: '#F59E0B', fontSize: 9, fontWeight: 900, background: '#F59E0B20', border: '1px solid #F59E0B44', borderRadius: 999, padding: '2px 8px' } }, String(props.count) + ' Pending');
}

// ---------- Opportunity row renderer ----------

function OpportunityRow(props: { symbol: string; type: string; probability: number; state: string }): React.ReactElement {
  return React.createElement('div', { style: { display: 'grid', gridTemplateColumns: '1fr 48px 1fr', gap: 4, padding: '6px 8px', borderBottom: '1px solid #1E293B' } },
    React.createElement('div', null,
      React.createElement('div', { style: { color: '#E2E8F0', fontSize: 10, fontWeight: 900 } }, props.symbol),
      React.createElement('div', { style: { color: '#94A3B8', fontSize: 8 } }, props.type)
    ),
    React.createElement('div', null,
      React.createElement('div', { style: { color: props.probability >= 60 ? '#22C55E' : '#F59E0B', fontSize: 11, fontWeight: 900 } }, String(props.probability) + '%')
    ),
    React.createElement('div', { style: { color: stateColor(props.state), fontSize: 9, fontWeight: 900, textTransform: 'uppercase', textAlign: 'right' } }, props.state.replace('_', ' '))
  );
}

// ---------- Main component ----------

const OpportunityQueue: React.FC = () => {
  const { opportunities, loading } = useOpportunityQueue();

  const isEmpty = !loading && opportunities.length === 0;

  const rows = opportunities.map((o, i) =>
    React.createElement(OpportunityRow, { key: o.symbol + '-' + i, symbol: o.symbol, type: o.type, probability: o.probability, state: o.state })
  );

  const bodyChildren = React.createElement('div', { style: { flex: 1, overflowY: 'auto', minHeight: 0 } }, ...rows);

  const widgetBody = React.createElement(WidgetBody, { loading: loading && opportunities.length === 0, empty: isEmpty, emptyState: EMPTY_STATE, children: bodyChildren } as any);

  const overlay = React.createElement(ConnectionStateOverlay, { state: 'connected', children: widgetBody } as any);

  return React.createElement(WidgetContainer, { title: 'Opportunity Queue', subtitle: 'Execution pipeline', action: React.createElement(PendingBadge, { count: opportunities.length }), children: overlay } as any);
};

export default React.memo(OpportunityQueue);
```

---

## 21. `backend_v2/layer19_capital/opportunity_allocator.py`

```python
from __future__ import annotations

from threading import RLock
from typing import Any


class OpportunityAllocator:
    """Prioritize high-conviction opportunities for capital deployment."""

    def __init__(self) -> None:
        self._lock = RLock()

    def prioritize(self, payload: dict[str, Any] | None) -> dict[str, Any]:
        with self._lock:
            opportunities = payload.get("opportunities", []) if payload else []
            prioritized = sorted(
                opportunities,
                key=lambda item: float(item.get("expected_return", 0.0)) * float(item.get("confidence", 0.0)),
                reverse=True,
            )
            return {"prioritized_opportunities": prioritized[:5]}
```

---

## API Contract Summary

| Endpoint | Method | Purpose | Hook |
|---|---|---|---|
| `/api/v1/opportunities` | GET | Backend-ranked opportunity list | `useOpportunities` |
| `/api/v1/opportunities/summary` | GET | KPI summary (totals, avg confidence, market bias) | `useOpportunitySummary` |
| `/api/v1/opportunities/{id}` | GET | Full opportunity detail | `useOpportunityDetails` |
| `/api/v1/opportunities/{id}/risk` | GET | Risk metrics (entry, SL, targets, Kelly) | `useOpportunityDetails` |
| `/api/v1/opportunities/{id}/technical` | GET | Technical snapshot (trend, VWAP, RSI, IV) | `useOpportunityDetails` |
| `/api/v1/opportunities/{id}/history` | GET | Historical performance (win rate, PF, Sharpe) | `useOpportunityDetails` |
| `/api/v1/opportunities/{id}/execution` | GET | Execution readiness (broker, risk, margin) | `useOpportunityDetails` |

## Data Flow

```
Scanner Pipeline (L5) → Probability (L6) → Brain (L6) → Signal (L7) → Risk (L8)
↓
OpportunityAllocator (L19) — prioritizes by expected_return × confidence
↓
GET /api/v1/opportunities (backend-ranked)
↓
opportunityApi.ts → useOpportunities / useOpportunitySummary
↓
OpportunitiesPage.tsx
  ├── OpportunityKPIBar (summary)
  ├── OpportunityFiltersBar (client-side filtering)
  ├── OpportunityTable (ranked list)
  └── OpportunityDrawer (detail: AI, Risk, Technical, Signals, History, Execution)
```

## Architecture Principles

- **Backend owns ranking** — `OpportunityAllocator.prioritize()` sorts by `expected_return × confidence`
- **Frontend is pure presentation** — no opportunity calculation, only filtering/display
- **Client-side filters only** — instrument/confidence/EV/strategy/direction/regime/search are UI concerns
- **Parallel detail loading** — `useOpportunityDetails` fetches 5 endpoints concurrently via `Promise.all`
- **Null-safe rendering** — all metrics render `--` when unavailable
- **Real-time via polling** — `usePolling` with DashboardRefreshManager integration

