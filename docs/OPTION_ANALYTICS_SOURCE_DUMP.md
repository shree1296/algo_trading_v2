# Option Analytics — Complete Source Code Dump

> **Page URL:** http://127.0.0.1:5173/options  
> **Frontend Location:** `frontend/src/option_analytics/`  
> **Backend Location:** `backend_v2/api/option_analytics_router.py` + `backend_v2/layer1_market/option_chain_service.py`

---

## Table of Contents

1. [Page Shell](#1-optionanalyticspagetsx-page-shell)
2. [Provider](#2-optionanalyticsprovidertsx-context-provider)
3. [API Service](#3-optionanalyticsapits-rest-service)
4. [Hooks](#4-hooks)
5. [TypeScript Types](#5-typescript-types)
6. [Components](#6-components)
7. [Backend Router](#7-backend-v2apioption_analytics_routerpy)
8. [Backend Option Chain Service](#8-backend-v2layer1_marketoption_chain_servicepy)

---

## 1) OptionAnalyticsPage.tsx (Page Shell)

```tsx
import { OptionAnalyticsProvider } from "./providers/OptionAnalyticsProvider";
import InstrumentSelector from "./components/InstrumentSelector/InstrumentSelector";
import ExpirySelector from "./components/ExpirySelector/ExpirySelector";
import ChainKPIBar from "./components/KPIBar/ChainKPIBar";
import OptionChainPanel from "./components/OptionChain/OptionChainPanel";
import GreeksPanel from "./components/Greeks/GreeksPanel";
import IVSmilePanel from "./components/IVSmile/IVSmilePanel";
import PCRMaxPainPanel from "./components/PCRMaxPain/PCRMaxPainPanel";
import OIAnalyticsPanel from "./components/OIAnalytics/OIAnalyticsPanel";
import IntradayAnalyticsPanel from "./components/IntradayAnalytics/IntradayAnalyticsPanel";
import AIInsightsPanel from "./components/AIInsights/AIInsightsPanel";

function OptionAnalyticsInner() {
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
      {/* Top bar: instrument + expiry selectors */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: 20,
          padding: "8px 16px",
          borderBottom: "1px solid #262F3D",
          background: "#0B1220",
          flexShrink: 0,
        }}
      >
        <div
          style={{
            fontSize: 14,
            fontWeight: 900,
            textTransform: "uppercase",
            letterSpacing: "0.08em",
            color: "#3B82F6",
          }}
        >
          Option Analytics
        </div>
        <InstrumentSelector />
        <ExpirySelector />
      </div>

      {/* Content */}
      <div style={{ flex: 1, overflow: "auto", padding: "0 14px 14px" }}>
        <ChainKPIBar />

        <div style={{ display: "grid", gridTemplateColumns: "1.6fr 1fr", gap: 8, marginBottom: 8 }}>
          <OptionChainPanel />
          <GreeksPanel />
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginBottom: 8 }}>
          <IVSmilePanel />
          <PCRMaxPainPanel />
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginBottom: 8 }}>
          <OIAnalyticsPanel />
          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 12px", flex: 1 }}>
              <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 6 }}>
                OI Change Distribution
              </div>
              <div style={{ color: "#64748B", fontSize: 10, fontWeight: 600, textAlign: "center", padding: 20 }}>
                Backend data will render OI Change by strike here.
              </div>
            </div>
          </div>
        </div>

        <div style={{ marginBottom: 8 }}>
          <IntradayAnalyticsPanel />
        </div>

        <AIInsightsPanel />
      </div>
    </div>
  );
}

export default function OptionAnalyticsPage() {
  return (
    <OptionAnalyticsProvider>
      <OptionAnalyticsInner />
    </OptionAnalyticsProvider>
  );
}
```

---

## 2) OptionAnalyticsProvider.tsx (Context Provider)

```tsx
import { createContext, useState, useCallback, useMemo, type ReactNode } from "react";

export interface OptionAnalyticsContextValue {
  instrument: string;
  expiry: string;
  setInstrument: (inst: string) => void;
  setExpiry: (exp: string) => void;
  availableInstruments: string[];
  availableExpiries: string[];
}

export const OptionAnalyticsContext = createContext<OptionAnalyticsContextValue | null>(null);

const DEFAULT_INSTRUMENTS = ["NIFTY", "BANKNIFTY", "FINNIFTY", "MIDCPNIFTY"];
const DEFAULT_EXPIRIES = ["nearest", "current", "next", "far"];

export function OptionAnalyticsProvider({ children }: { children: ReactNode }) {
  const [instrument, setInstrumentState] = useState("NIFTY");
  const [expiry, setExpiryState] = useState("nearest");
  const [availableInstruments] = useState(DEFAULT_INSTRUMENTS);
  const [availableExpiries] = useState(DEFAULT_EXPIRIES);

  const setInstrument = useCallback((inst: string) => {
    setInstrumentState(inst);
  }, []);

  const setExpiry = useCallback((exp: string) => {
    setExpiryState(exp);
  }, []);

  const value = useMemo<OptionAnalyticsContextValue>(
    () => ({ instrument, expiry, setInstrument, setExpiry, availableInstruments, availableExpiries }),
    [instrument, expiry, setInstrument, setExpiry, availableInstruments, availableExpiries]
  );

  return <OptionAnalyticsContext.Provider value={value}>{children}</OptionAnalyticsContext.Provider>;
}
```

---

## 3) optionAnalyticsApi.ts (REST Service)

```ts
import axios from "axios";
import { API_BASE } from "../../config/api";
import type { ChainSummaryResponse } from "../types/analytics";
import type { OptionChainResponse } from "../types/option_chain";
import type { GreeksResponse } from "../types/greeks";
import type { IVSmileResponse } from "../types/iv";
import type { PCRMaxPainResponse } from "../types/pcr";
import type { OIAnalyticsResponse } from "../types/oi";
import type { IntradayAnalyticsResponse, OptionInsightsResponse } from "../types/analytics";

const api = axios.create({
  baseURL: API_BASE,
  timeout: 15000,
});

function params(instrument: string, expiry: string) {
  return { instrument, expiry };
}

export async function getChainSummary(instrument: string, expiry: string): Promise<ChainSummaryResponse> {
  const resp = await api.get("/api/v1/option-analytics/summary", { params: params(instrument, expiry) });
  return resp.data;
}

export async function getOptionChain(instrument: string, expiry: string): Promise<OptionChainResponse> {
  const resp = await api.get("/api/v1/option-analytics/chain", { params: params(instrument, expiry) });
  return resp.data;
}

export async function getGreeks(instrument: string, expiry: string): Promise<GreeksResponse> {
  const resp = await api.get("/api/v1/option-analytics/greeks", { params: params(instrument, expiry) });
  return resp.data;
}

export async function getIVSmile(instrument: string, expiry: string): Promise<IVSmileResponse> {
  const resp = await api.get("/api/v1/option-analytics/iv-smile", { params: params(instrument, expiry) });
  return resp.data;
}

export async function getPCRMaxPain(instrument: string, expiry: string): Promise<PCRMaxPainResponse> {
  const resp = await api.get("/api/v1/option-analytics/pcr-maxpain", { params: params(instrument, expiry) });
  return resp.data;
}

export async function getOIAnalytics(instrument: string, expiry: string): Promise<OIAnalyticsResponse> {
  const resp = await api.get("/api/v1/option-analytics/oi", { params: params(instrument, expiry) });
  return resp.data;
}

export async function getIntradayAnalytics(instrument: string, expiry: string): Promise<IntradayAnalyticsResponse> {
  const resp = await api.get("/api/v1/option-analytics/intraday", { params: params(instrument, expiry) });
  return resp.data;
}

export async function getOptionInsights(instrument: string, expiry: string): Promise<OptionInsightsResponse> {
  const resp = await api.get("/api/v1/option-analytics/insights", { params: params(instrument, expiry) });
  return resp.data;
}
```

---

## 4) Hooks

### 4.1 useOptionAnalyticsContext.ts

```ts
import { useContext } from "react";
import { OptionAnalyticsContext, type OptionAnalyticsContextValue } from "../providers/OptionAnalyticsProvider";

export function useOptionAnalyticsContext(): OptionAnalyticsContextValue {
  const ctx = useContext(OptionAnalyticsContext);
  if (!ctx) {
    throw new Error("useOptionAnalyticsContext must be used within OptionAnalyticsProvider");
  }
  return ctx;
}
```

### 4.2 usePollingWithParams.ts

```ts
import { useState, useEffect, useRef, useCallback } from "react";
import { useOptionAnalyticsContext } from "./useOptionAnalyticsContext";

/**
 * Generic polling hook that re-fetches when instrument/expiry changes.
 * Uses the shared dashboard refresh manager or its own internal interval.
 */
export function usePollingWithParams<T>(
  fetcher: (instrument: string, expiry: string) => Promise<T>,
  intervalMs: number,
  defaultValue: T
): { data: T; loading: boolean; error: string | null } {
  const { instrument, expiry } = useOptionAnalyticsContext();
  const [data, setData] = useState<T>(defaultValue);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const intervalRef = useRef<ReturnType<typeof setInterval> | undefined>(undefined);
  const mountedRef = useRef(true);

  const fetchData = useCallback(async () => {
    try {
      const result = await fetcher(instrument, expiry);
      if (mountedRef.current) {
        setData(result);
        setError(null);
      }
    } catch (e: unknown) {
      if (mountedRef.current) {
        setError(e instanceof Error ? e.message : String(e));
      }
    } finally {
      if (mountedRef.current) setLoading(false);
    }
  }, [fetcher, instrument, expiry]);

  useEffect(() => {
    mountedRef.current = true;
    setLoading(true);
    fetchData();

    intervalRef.current = setInterval(fetchData, intervalMs);

    return () => {
      mountedRef.current = false;
      if (intervalRef.current) clearInterval(intervalRef.current);
    };
  }, [fetchData, intervalMs]);

  return { data, loading, error };
}
```

### 4.3 useChainSummary.ts

```ts
import { usePollingWithParams } from "./usePollingWithParams";
import { getChainSummary } from "../services/optionAnalyticsApi";
import type { ChainSummaryResponse } from "../types/analytics";

const DEFAULT: ChainSummaryResponse = {
  instrument: "", expiry: "", spot: 0, atm: 0, pcr: 0, maxPain: 0, iv: 0,
  marketBias: "", oiTrend: "", gammaBias: "", volume: 0, putCallVolume: 0, updatedAt: "",
};

export function useChainSummary() {
  return usePollingWithParams(getChainSummary, 500, DEFAULT);
}
```

### 4.4 useOptionChain.ts

```ts
import { usePollingWithParams } from "./usePollingWithParams";
import { getOptionChain } from "../services/optionAnalyticsApi";
import type { OptionChainResponse } from "../types/option_chain";

const DEFAULT: OptionChainResponse = { instrument: "", expiry: "", spot: 0, atm: 0, chain: [], updatedAt: "" };

export function useOptionChain() {
  return usePollingWithParams(getOptionChain, 500, DEFAULT);
}
```

### 4.5 useGreeks.ts

```ts
import { usePollingWithParams } from "./usePollingWithParams";
import { getGreeks } from "../services/optionAnalyticsApi";
import type { GreeksResponse } from "../types/greeks";

const DEFAULT: GreeksResponse = { instrument: "", expiry: "", greeks: [], updatedAt: "" };

export function useGreeks() {
  return usePollingWithParams(getGreeks, 1000, DEFAULT);
}
```

### 4.6 useIVSmile.ts

```ts
import { usePollingWithParams } from "./usePollingWithParams";
import { getIVSmile } from "../services/optionAnalyticsApi";
import type { IVSmileResponse } from "../types/iv";

const DEFAULT: IVSmileResponse = { instrument: "", expiry: "", currentIv: [], previousIv: [], atmIv: 0, skew: 0, smile: 0, termStructure: [], updatedAt: "" };

export function useIVSmile() {
  return usePollingWithParams(getIVSmile, 2000, DEFAULT);
}
```

### 4.7 usePCRMaxPain.ts

```ts
import { usePollingWithParams } from "./usePollingWithParams";
import { getPCRMaxPain } from "../services/optionAnalyticsApi";
import type { PCRMaxPainResponse } from "../types/pcr";

const DEFAULT: PCRMaxPainResponse = { instrument: "", expiry: "", pcr: 0, pcrTrend: "", pcrChange: 0, pcrSignal: "", maxPain: 0, maxPainPrevious: 0, maxPainDistance: 0, maxPainMovement: "", bias: "", interpretation: "", timeline: [], updatedAt: "" };

export function usePCRMaxPain() {
  return usePollingWithParams(getPCRMaxPain, 1000, DEFAULT);
}
```

### 4.8 useOIAnalytics.ts

```ts
import { usePollingWithParams } from "./usePollingWithParams";
import { getOIAnalytics } from "../services/optionAnalyticsApi";
import type { OIAnalyticsResponse } from "../types/oi";

const DEFAULT: OIAnalyticsResponse = { instrument: "", expiry: "", highestCallOi: 0, highestCallOiStrike: 0, highestPutOi: 0, highestPutOiStrike: 0, oiConcentration: 0, support: 0, resistance: 0, writing: "", unwinding: "", freshBuildUp: "", strikeRanking: [], updatedAt: "" };

export function useOIAnalytics() {
  return usePollingWithParams(getOIAnalytics, 1000, DEFAULT);
}
```

### 4.9 useIntradayAnalytics.ts

```ts
import { usePollingWithParams } from "./usePollingWithParams";
import { getIntradayAnalytics } from "../services/optionAnalyticsApi";
import type { IntradayAnalyticsResponse } from "../types/analytics";

const DEFAULT: IntradayAnalyticsResponse = { instrument: "", expiry: "", oiTimeline: [], pcrTimeline: [], maxPainTimeline: [], ivTimeline: [], volumeTimeline: [], greeksTimeline: [], updatedAt: "" };

export function useIntradayAnalytics() {
  return usePollingWithParams(getIntradayAnalytics, 2000, DEFAULT);
}
```

### 4.10 useOptionInsights.ts

```ts
import { usePollingWithParams } from "./usePollingWithParams";
import { getOptionInsights } from "../services/optionAnalyticsApi";
import type { OptionInsightsResponse } from "../types/analytics";

const DEFAULT: OptionInsightsResponse = { instrument: "", expiry: "", bias: "", summary: "", expectedMove: "", confidence: 0, factors: [], updatedAt: "" };

export function useOptionInsights() {
  return usePollingWithParams(getOptionInsights, 2000, DEFAULT);
}
```

---

## 5) TypeScript Types

### 5.1 types/analytics.ts

```ts
export interface ChainSummaryResponse {
  instrument: string;
  expiry: string;
  spot: number;
  atm: number;
  pcr: number;
  maxPain: number;
  iv: number;
  marketBias: string;
  oiTrend: string;
  gammaBias: string;
  volume: number;
  putCallVolume: number;
  updatedAt: string;
}

export interface IntradayAnalyticsResponse {
  instrument: string;
  expiry: string;
  oiTimeline: { time: string; value: number }[];
  pcrTimeline: { time: string; value: number }[];
  maxPainTimeline: { time: string; value: number }[];
  ivTimeline: { time: string; value: number }[];
  volumeTimeline: { time: string; value: number }[];
  greeksTimeline: { time: string; delta: number; gamma: number; theta: number; vega: number }[];
  updatedAt: string;
}

export interface OptionInsightsResponse {
  instrument: string;
  expiry: string;
  bias: string;
  summary: string;
  expectedMove: string;
  confidence: number;
  factors: string[];
  updatedAt: string;
}
```

### 5.2 types/option_chain.ts

```ts
export interface ChainRow {
  strike: number;
  isAtm: boolean;
  isItm: boolean;
  isOtm: boolean;

  // CALL side
  ce_oi: number;
  ce_oi_change: number;
  ce_volume: number;
  ce_iv: number;
  ce_delta: number;
  ce_gamma: number;
  ce_theta: number;
  ce_vega: number;
  ce_ltp: number;
  ce_bid: number;
  ce_ask: number;

  // PUT side
  pe_oi: number;
  pe_oi_change: number;
  pe_volume: number;
  pe_iv: number;
  pe_delta: number;
  pe_gamma: number;
  pe_theta: number;
  pe_vega: number;
  pe_ltp: number;
  pe_bid: number;
  pe_ask: number;
}

export interface OptionChainResponse {
  instrument: string;
  expiry: string;
  spot: number;
  atm: number;
  chain: ChainRow[];
  updatedAt: string;
}
```

### 5.3 types/greeks.ts

```ts
export interface GreeksPoint {
  strike: number;
  ce_delta: number;
  ce_gamma: number;
  ce_theta: number;
  ce_vega: number;
  ce_rho: number;
  pe_delta: number;
  pe_gamma: number;
  pe_theta: number;
  pe_vega: number;
  pe_rho: number;
}

export interface GreeksResponse {
  instrument: string;
  expiry: string;
  greeks: GreeksPoint[];
  updatedAt: string;
}
```

### 5.4 types/iv.ts

```ts
export interface IVPoint {
  strike: number;
  ce_iv: number;
  pe_iv: number;
  atmIv: number;
  skew: number;
}

export interface IVSmileResponse {
  instrument: string;
  expiry: string;
  currentIv: IVPoint[];
  previousIv: IVPoint[];
  atmIv: number;
  skew: number;
  smile: number;
  termStructure: { expiry: string; atmIv: number }[];
  updatedAt: string;
}
```

### 5.5 types/oi.ts

```ts
export interface OIAnalyticsResponse {
  instrument: string;
  expiry: string;
  highestCallOi: number;
  highestCallOiStrike: number;
  highestPutOi: number;
  highestPutOiStrike: number;
  oiConcentration: number;
  support: number;
  resistance: number;
  writing: string;
  unwinding: string;
  freshBuildUp: string;
  strikeRanking: { strike: number; callOi: number; putOi: number; changeCall: number; changePut: number }[];
  updatedAt: string;
}
```

### 5.6 types/pcr.ts

```ts
export interface PCRMaxPainResponse {
  instrument: string;
  expiry: string;
  pcr: number;
  pcrTrend: string;
  pcrChange: number;
  pcrSignal: string;
  maxPain: number;
  maxPainPrevious: number;
  maxPainDistance: number;
  maxPainMovement: string;
  bias: string;
  interpretation: string;
  timeline: { time: string; pcr: number; maxPain: number }[];
  updatedAt: string;
}
```

---

## 6) Components

### 6.1 InstrumentSelector.tsx

```tsx
import { memo } from "react";
import { useOptionAnalyticsContext } from "../../hooks/useOptionAnalyticsContext";

const _InstrumentSelector = memo(function InstrumentSelector() {
  const { instrument, setInstrument, availableInstruments } = useOptionAnalyticsContext();

  return (
    <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
      <span style={{ color: "#64748B", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em" }}>
        Instrument
      </span>
      <div style={{ display: "flex", gap: 4 }}>
        {availableInstruments.map((inst) => (
          <button
            key={inst}
            onClick={() => setInstrument(inst)}
            style={{
              background: instrument === inst ? "#1E293B" : "transparent",
              border: instrument === inst ? "1px solid #3B82F6" : "1px solid #262F3D",
              color: instrument === inst ? "#60A5FA" : "#94A3B8",
              borderRadius: 6,
              padding: "5px 12px",
              cursor: "pointer",
              fontSize: 11,
              fontWeight: 700,
              textTransform: "uppercase",
              letterSpacing: "0.04em",
              transition: "all 0.15s",
            }}
          >
            {inst}
          </button>
        ))}
      </div>
    </div>
  );
});

export default _InstrumentSelector;
```

### 6.2 ExpirySelector.tsx

```tsx
import { memo } from "react";
import { useOptionAnalyticsContext } from "../../hooks/useOptionAnalyticsContext";

const _ExpirySelector = memo(function ExpirySelector() {
  const { expiry, setExpiry, availableExpiries } = useOptionAnalyticsContext();

  return (
    <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
      <span style={{ color: "#64748B", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em" }}>
        Expiry
      </span>
      <div style={{ display: "flex", gap: 4 }}>
        {availableExpiries.map((exp) => (
          <button
            key={exp}
            onClick={() => setExpiry(exp)}
            style={{
              background: expiry === exp ? "#1E293B" : "transparent",
              border: expiry === exp ? "1px solid #3B82F6" : "1px solid #262F3D",
              color: expiry === exp ? "#60A5FA" : "#94A3B8",
              borderRadius: 6,
              padding: "5px 12px",
              cursor: "pointer",
              fontSize: 11,
              fontWeight: 700,
              textTransform: "capitalize",
              letterSpacing: "0.04em",
            }}
          >
            {exp}
          </button>
        ))}
      </div>
    </div>
  );
});

export default _ExpirySelector;
```

### 6.3 ChainKPIBar.tsx

```tsx
import { memo } from "react";
import { useChainSummary } from "../../hooks/useChainSummary";

function fmtMoney(v: number): string {
  return v.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function fmtPct(v: number): string {
  return `${v.toFixed(2)}`;
}

const _ChainKPIBar = memo(function ChainKPIBar() {
  const { data, loading } = useChainSummary();

  const items = [
    { label: "Spot", value: loading ? "--" : fmtMoney(data.spot), color: "#F8FAFC" },
    { label: "ATM", value: loading ? "--" : fmtMoney(data.atm), color: "#F59E0B" },
    { label: "PCR", value: loading ? "--" : fmtPct(data.pcr), color: "#3B82F6" },
    { label: "Max Pain", value: loading ? "--" : fmtMoney(data.maxPain), color: "#A855F7" },
    { label: "IV", value: loading ? "--" : `${fmtPct(data.iv)}%`, color: data.iv > 30 ? "#EF4444" : "#22C55E" },
    { label: "Bias", value: loading ? "--" : data.marketBias || "---", color: data.marketBias === "Bullish" ? "#22C55E" : data.marketBias === "Bearish" ? "#EF4444" : "#94A3B8" },
    { label: "OI Trend", value: loading ? "--" : data.oiTrend || "---", color: data.oiTrend === "Rising" ? "#22C55E" : data.oiTrend === "Falling" ? "#EF4444" : "#94A3B8" },
    { label: "Gamma Bias", value: loading ? "--" : data.gammaBias || "---", color: data.gammaBias === "Positive" ? "#22C55E" : data.gammaBias === "Negative" ? "#EF4444" : "#94A3B8" },
    { label: "Volume", value: loading ? "--" : data.volume.toLocaleString(), color: "#F8FAFC" },
    { label: "P/C Vol", value: loading ? "--" : fmtPct(data.putCallVolume), color: "#3B82F6" },
  ];

  return (
    <div style={{ display: "grid", gridTemplateColumns: "repeat(10, 1fr)", gap: 6, padding: "8px 0" }}>
      {items.map((item) => (
        <div key={item.label} style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 8, padding: "8px 10px", display: "flex", flexDirection: "column", gap: 2 }}>
          <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em" }}>{item.label}</div>
          <div style={{ color: item.color, fontSize: 14, fontWeight: 900, lineHeight: 1.1, fontFamily: "'JetBrains Mono', monospace" }}>{item.value}</div>
        </div>
      ))}
    </div>
  );
});

export default _ChainKPIBar;
```

### 6.4 OptionChainPanel.tsx

```tsx
import { memo, useMemo } from "react";
import { useOptionChain } from "../../hooks/useOptionChain";

const _OptionChainPanel = memo(function OptionChainPanel() {
  const { data, loading } = useOptionChain();

  const rows = useMemo(() => data.chain ?? [], [data.chain]);

  const headerStyle: React.CSSProperties = {
    position: "sticky", top: 0, zIndex: 2, background: "#0B1220",
    borderBottom: "1px solid #262F3D", padding: "6px 4px",
    color: "#64748B", fontSize: 8, fontWeight: 900,
    textTransform: "uppercase", letterSpacing: "0.06em", whiteSpace: "nowrap",
  };

  const cellStyle = (row: typeof rows[0], field: string): React.CSSProperties => ({
    padding: "3px 4px",
    fontSize: 10,
    fontWeight: 700,
    fontFamily: "'JetBrains Mono', monospace",
    color: row.isAtm ? "#F59E0B" : "#E2E8F0",
    background: row.isAtm ? "#1E293B" : "transparent",
    textAlign: "right" as const,
    borderRight: row.isAtm ? "2px solid #F59E0B" : "1px solid #1E293B",
  });

  const cols = 11; // CE: OI, OI Chg, Vol, IV, LTP | Strike | PE: LTP, IV, Vol, OI Chg, OI

  if (loading && rows.length === 0) {
    return <div style={{ padding: 30, color: "#64748B", fontSize: 12, textAlign: "center" }}>Loading chain...</div>;
  }

  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, overflow: "hidden", display: "flex", flexDirection: "column", height: "100%" }}>
      {/* Header */}
      <div style={{ display: "grid", gridTemplateColumns: `repeat(${cols}, 1fr) 60px repeat(${cols}, 1fr)`, ...headerStyle }}>
        <div>CE OI</div><div>ΔOI</div><div>Vol</div><div>IV</div><div>LTP</div>
        <div style={{ gridColumn: "span 1" }}>Strike</div>
        <div>LTP</div><div>IV</div><div>Vol</div><div>ΔOI</div><div>PE OI</div>
      </div>

      <div style={{ flex: 1, overflowY: "auto" }}>
        {rows.map((row) => (
          <div key={row.strike} style={{ display: "grid", gridTemplateColumns: `repeat(${cols}, 1fr) 60px repeat(${cols}, 1fr)`, borderBottom: "1px solid #1E293B" }}>
            {/* CALL side */}
            <div style={cellStyle(row, "ce_oi")}>{row.ce_oi.toLocaleString()}</div>
            <div style={{ ...cellStyle(row, "ce_oi_change"), color: row.ce_oi_change >= 0 ? "#22C55E" : "#EF4444" }}>{row.ce_oi_change >= 0 ? "+" : ""}{row.ce_oi_change.toLocaleString()}</div>
            <div style={cellStyle(row, "ce_volume")}>{row.ce_volume.toLocaleString()}</div>
            <div style={{ ...cellStyle(row, "ce_iv"), color: row.ce_iv > 30 ? "#EF4444" : "#3B82F6" }}>{row.ce_iv.toFixed(1)}%</div>
            <div style={cellStyle(row, "ce_ltp")}>{row.ce_ltp.toFixed(2)}</div>

            {/* Strike (center) */}
            <div style={{ ...cellStyle(row, "strike"), background: row.isAtm ? "#1E293B" : row.isItm ? "#22C55E0A" : row.isOtm ? "#EF44440A" : "transparent", color: row.isAtm ? "#F59E0B" : "#F8FAFC", fontWeight: 900, textAlign: "center" }}>
              {row.strike}
              {row.isAtm ? <span style={{ color: "#F59E0B", marginLeft: 2, fontSize: 8 }}>▲</span> : null}
            </div>

            {/* PUT side */}
            <div style={cellStyle(row, "pe_ltp")}>{row.pe_ltp.toFixed(2)}</div>
            <div style={{ ...cellStyle(row, "pe_iv"), color: row.pe_iv > 30 ? "#EF4444" : "#3B82F6" }}>{row.pe_iv.toFixed(1)}%</div>
            <div style={cellStyle(row, "pe_volume")}>{row.pe_volume.toLocaleString()}</div>
            <div style={{ ...cellStyle(row, "pe_oi_change"), color: row.pe_oi_change >= 0 ? "#22C55E" : "#EF4444" }}>{row.pe_oi_change >= 0 ? "+" : ""}{row.pe_oi_change.toLocaleString()}</div>
            <div style={cellStyle(row, "pe_oi")}>{row.pe_oi.toLocaleString()}</div>
          </div>
        ))}
      </div>
    </div>
  );
});

export default _OptionChainPanel;
```

### 6.5 GreeksPanel.tsx

```tsx
import { memo } from "react";
import { useGreeks } from "../../hooks/useGreeks";

const _GreeksPanel = memo(function GreeksPanel() {
  const { data, loading } = useGreeks();

  if (loading && data.greeks.length === 0) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading Greeks...</div></Panel>;
  }

  return (
    <Panel>
      <div style={{ display: "grid", gridTemplateColumns: "60px repeat(9, 1fr)", gap: 2, fontSize: 8, fontWeight: 900, color: "#64748B", textTransform: "uppercase", letterSpacing: "0.04em", borderBottom: "1px solid #262F3D", paddingBottom: 4, marginBottom: 4 }}>
        <div>Strike</div>
        <div>CE δ</div><div>CE γ</div><div>CE θ</div><div>CE ν</div>
        <div>PE δ</div><div>PE γ</div><div>PE θ</div><div>PE ν</div>
      </div>
      <div style={{ maxHeight: 280, overflowY: "auto" }}>
        {data.greeks.slice(0, 30).map((g) => (
          <div key={g.strike} style={{ display: "grid", gridTemplateColumns: "60px repeat(9, 1fr)", gap: 2, padding: "3px 0", borderBottom: "1px solid #1E293B", fontSize: 10, fontWeight: 700, fontFamily: "'JetBrains Mono', monospace", color: "#E2E8F0" }}>
            <div style={{ color: "#F59E0B", fontWeight: 900 }}>{g.strike}</div>
            <GreekVal v={g.ce_delta} />
            <GreekVal v={g.ce_gamma} />
            <GreekVal v={g.ce_theta} isNeg />
            <GreekVal v={g.ce_vega} />
            <GreekVal v={g.pe_delta} isNeg />
            <GreekVal v={g.pe_gamma} />
            <GreekVal v={g.pe_theta} isNeg />
            <GreekVal v={g.pe_vega} />
          </div>
        ))}
      </div>
    </Panel>
  );
});

function GreekVal({ v, isNeg }: { v: number; isNeg?: boolean }) {
  const color = isNeg && v < 0 ? "#EF4444" : "#22C55E";
  return <div style={{ color }}>{v.toFixed(4)}</div>;
}

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 12px", height: "100%", display: "flex", flexDirection: "column" }}>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 8 }}>Greeks</div>
      {children}
    </div>
  );
}

export default _GreeksPanel;
```

### 6.6 IVSmilePanel.tsx

```tsx
import { memo } from "react";
import { useIVSmile } from "../../hooks/useIVSmile";

const _IVSmilePanel = memo(function IVSmilePanel() {
  const { data, loading } = useIVSmile();

  if (loading && data.currentIv.length === 0) {
    return <Panel><div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading IV curve...</div></Panel>;
  }

  return (
    <Panel>
      {/* Summary metrics */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 6, marginBottom: 8 }}>
        <Metric label="ATM IV" value={`${data.atmIv.toFixed(1)}%`} color={data.atmIv > 30 ? "#EF4444" : "#22C55E"} />
        <Metric label="Skew" value={data.skew.toFixed(2)} color={data.skew > 0 ? "#22C55E" : "#EF4444"} />
        <Metric label="Smile" value={data.smile.toFixed(2)} color="#F59E0B" />
      </div>

      {/* IV curve table */}
      <div style={{ display: "grid", gridTemplateColumns: "60px 1fr 1fr", gap: 2, color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", borderBottom: "1px solid #262F3D", paddingBottom: 4, marginBottom: 4 }}>
        <div>Strike</div><div>CE IV</div><div>PE IV</div>
      </div>
      <div style={{ maxHeight: 180, overflowY: "auto" }}>
        {data.currentIv.slice(0, 20).map((pt) => (
          <div key={pt.strike} style={{ display: "grid", gridTemplateColumns: "60px 1fr 1fr", gap: 2, padding: "2px 0", borderBottom: "1px solid #1E293B", fontSize: 10, fontWeight: 700, fontFamily: "'JetBrains Mono', monospace", color: "#E2E8F0" }}>
            <div style={{ color: pt.strike === data.atmIv ? "#F59E0B" : "#E2E8F0" }}>{pt.strike}</div>
            <div style={{ color: pt.ce_iv > 30 ? "#EF4444" : "#3B82F6" }}>{pt.ce_iv.toFixed(1)}%</div>
            <div style={{ color: pt.pe_iv > 30 ? "#EF4444" : "#3B82F6" }}>{pt.pe_iv.toFixed(1)}%</div>
          </div>
        ))}
      </div>

      {/* Term structure */}
      {data.termStructure.length > 0 && (
        <div style={{ marginTop: 8 }}>
          <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", marginBottom: 4 }}>Term Structure</div>
          <div style={{ display: "flex", gap: 6 }}>
            {data.termStructure.map((t) => (
              <div key={t.expiry} style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, padding: "4px 8px", fontSize: 9, fontWeight: 700 }}>
                <div style={{ color: "#64748B" }}>{t.expiry}</div>
                <div style={{ color: "#F8FAFC" }}>{t.atmIv.toFixed(1)}%</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </Panel>
  );
});

function Metric({ label, value, color }: { label: string; value: string; color: string }) {
  return (
    <div style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, padding: "6px 8px" }}>
      <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase" }}>{label}</div>
      <div style={{ color, fontSize: 12, fontWeight: 900, fontFamily: "'JetBrains Mono', monospace" }}>{value}</div>
    </div>
  );
}

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "
