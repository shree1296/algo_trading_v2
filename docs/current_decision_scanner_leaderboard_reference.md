# Current Decision + Scanner Leaderboard Reference

Generated from the workspace on 2026-08-01.

This document consolidates the current frontend and backend implementation for the current decision widget and the scanner leaderboard.

## 1) Frontend: Current Decision

### File: frontend/src/trading_cockpit/TradingCockpit.tsx
```tsx
/**
 * TradingCockpit — Layout Container ONLY.
 *
 * Mirrors tradingcockpitpage.md structure EXACTLY (kebab-case class names).
 * Each widget owns its own hook and API. No parent-level orchestration,
 * no business logic, no hardcoded data, no derived values.
 *
 * Widgets:
 *   ROW 1 — grid-row-1: TradingCockpitCurrentDecision + LiveScannerLeaderboard
 *   ROW 2 — grid-row-2: PortfolioSummary + WinningEdgePanel + ExecutionStatus
 *   ROW 3 — grid-row-3: AIReasoning
 *   Bottom — SystemHealthRibbon (unchanged)
 */

import styles from './TradingCockpit.module.css';
import TradingCockpitCurrentDecision from './components/CurrentDecision/TradingCockpitCurrentDecision';
import LiveScannerLeaderboard from './components/Scanner/LiveScannerLeaderboard';
import PortfolioSummary from './components/Portfolio/PortfolioSummary';
import WinningEdgePanel from './components/WinningEdge/WinningEdgePanel';
import ExecutionStatus from './components/ExecutionStatus/ExecutionStatus';
import AIReasoning from './components/AI/AIReasoning';
import SystemHealthRibbon from './components/Health/SystemHealthRibbon';

export default function TradingCockpit() {
  return (
    <div className={styles['dashboard-wrapper']}>
      <div className={styles['main-content']}>
        {/* ROW 1 — Decision + Scanner */}
        <div className={`${styles['grid-row']} ${styles['grid-row-1']}`}>
          <TradingCockpitCurrentDecision />
          <LiveScannerLeaderboard />
        </div>

        {/* ROW 2 — Portfolio + Edge + Execution */}
        <div className={`${styles['grid-row']} ${styles['grid-row-2']}`}>
          <PortfolioSummary />
          <WinningEdgePanel />
          <ExecutionStatus />
        </div>

        {/* ROW 3 — AI Reasoning */}
        <div className={`${styles['grid-row']} ${styles['grid-row-3']}`}>
          <AIReasoning />
        </div>
      </div>

      {/* BOTTOM RIBBON — System Health (approved layout) */}
      <SystemHealthRibbon />
    </div>
  );
}
```

### File: frontend/src/trading_cockpit/components/CurrentDecision/TradingCockpitCurrentDecision.tsx
```tsx
/**
 * TradingCockpitCurrentDecision — Current Decision widget for Trading Cockpit.
 *
 * Mirrors the `CURRENT DECISION` card markup from tradingcockpitpage.md EXACTLY
 * (kebab-case class names from the shared CSS module).
 *
 * Layout:
 *   Header: "CURRENT DECISION" + LIVE badge | time + bell
 *   3-col top: Instrument | AI Signal | Execution Decision
 *   6-col stats: Probability, Brain Score, Confidence, Scanner, Risk, Liquidity
 *   Pipeline: 9-step circles with labels + "7 / 9" count
 *   Rejection Details: 3-col grid (Stage | Rule | Reason) + Trace/Latency/Event
 *
 * Every displayed value originates from backend runtime via useCurrentDecision().
 * No hardcoded values. No derived metrics.
 */

import React from 'react';
import { useCurrentDecision } from '../../../dashboard_v2/Hooks/useCurrentDecision';
import { useDashboard } from '../../../dashboard_v2/Hooks/useDashboard';
import styles from '../../TradingCockpit.module.css';

// ── Helpers ──────────────────────────────────────────────────

function formatTime(iso: string | null | undefined): string {
  if (!iso) return '--:--:--';
  try {
    return new Date(iso).toLocaleTimeString('en-IN', { hour12: false });
  } catch {
    return '--:--:--';
  }
}

function formatPct(v: number | null | undefined): string {
  if (v == null || !isFinite(v)) return '--';
  return v.toFixed(1) + '%';
}

function formatNum(v: number | null | undefined): string {
  if (v == null || !isFinite(v)) return '--';
  return v.toFixed(1);
}

function traceShort(traceId: string | null | undefined): string {
  if (!traceId) return '--';
  return traceId.length > 16 ? traceId.slice(0, 4) + '...' + traceId.slice(-6) : traceId;
}

function getSignal(action: string | undefined): 'BUY CALL' | 'BUY PUT' | 'NO TRADE' {
  if (action === 'BUY_CALL') return 'BUY CALL';
  if (action === 'BUY_PUT') return 'BUY PUT';
  return 'NO TRADE';
}

function isFailedState(state: string | undefined): boolean {
  return state === 'RISK_FAIL' || state === 'ADAPTIVE_FAIL' || state === 'AUTO_BLOCKED';
}

// ── Pipeline Stage Helpers ───────────────────────────────────

interface PipelineStage {
  id: string;
  label: string;
  status: 'completed' | 'running' | 'rejected' | 'waiting';
}

const PIPELINE_STAGES: Omit<PipelineStage, 'status'>[] = [
  { id: 'scorer', label: 'Scorer' },
  { id: 'probability', label: 'Probability' },
  { id: 'brain', label: 'Brain' },
  { id: 'signal', label: 'Signal' },
  { id: 'risk', label: 'Risk' },
  { id: 'liquidity', label: 'Liquidity' },
  { id: 'capital', label: 'Capital' },
  { id: 'execution', label: 'Execution' },
  { id: 'broker', label: 'Broker' },
];

function pipelineStagesFromBackend(pipeline: Array<{id: string; label: string; status: string}> | undefined | null): PipelineStage[] {
  if (!pipeline || pipeline.length === 0) {
    return PIPELINE_STAGES.map(s => ({ ...s, status: 'waiting' as PipelineStage['status'] }));
  }
  return pipeline.map(s => ({
    id: s.id,
    label: s.label,
    status: s.status as PipelineStage['status'],
  }));
}

// ── Main Component ───────────────────────────────────────────

const TradingCockpitCurrentDecision: React.FC = () => {
  const { data: decision, loading, error } = useCurrentDecision();
  const dashboard = useDashboard();

  const hasDecision = !!decision && !loading && !error;
  const signal = getSignal(decision?.action);
  const isRejected = isFailedState(decision?.state);

  const probability = decision?.probability ?? null;
  const confidence = decision?.confidence ?? null;
  const brainScore = decision?.brainScore ?? null;
  const scannerScore = decision?.scannerScore ?? null;

  const riskUpper = (decision?.risk ?? '--').toUpperCase();
  const liquidityRaw = (decision?.liquidity ?? '--').toUpperCase();
  const liquidityStatus = liquidityRaw === 'PASS' ? 'PASS' : liquidityRaw === 'FAIL' ? 'FAIL' : '--';

  const stages = pipelineStagesFromBackend(decision?.pipeline);
  const completedCount = stages.filter(s => s.status === 'completed' || s.status === 'rejected').length;
  const totalCount = stages.length;

  const currentTime = dashboard?.data?.currentTime ?? formatTime(decision?.lastUpdated);
  const derivedEvent = decision?.eventName ?? '--';

  const instrumentSymbol = hasDecision ? (decision?.symbol || '--') : '--';
  const instrumentDetail = hasDecision
    ? `${decision?.instrument?.strike ?? '--'} ${decision?.instrument?.optionType ?? '--'} • ${decision?.instrument?.expiry ?? '--'}`
    : '--';
  const layerTag = decision?.instrument?.layer != null ? `LAYER ${decision.instrument.layer}` : null;

  const stageStatusClass = (status: PipelineStage['status']): string => {
    if (status === 'completed') return `${styles['step-circle']} ${styles.success}`;
    if (status === 'rejected') return `${styles['step-circle']} ${styles.fail}`;
    return styles['step-circle'];
  };

  const stageSymbol = (status: PipelineStage['status']): string => {
    if (status === 'completed') return '✓';
    if (status === 'rejected') return '✕';
    return '';
  };

  return (
    <div className={styles.card}>
      {/* HEADER */}
      <div className={styles['card-header']}>
        <span>
          CURRENT DECISION <span className={`${styles.badge} ${styles.green}`}>LIVE</span>
        </span>
        <div className={styles['header-icons']}>
          <span>🕒 {currentTime}</span>
          <span>🔔</span>
        </div>
      </div>

      {/* 3-COLUMN TOP SECTION */}
      <div className={styles['decision-main-grid']}>
        <div className={styles['decision-block']}>
          <div className={styles.label}>INSTRUMENT</div>
          <div className={styles['value-lg']}>{instrumentSymbol}</div>
          <div className={styles['sub-value']}>{instrumentDetail}</div>
        </div>
        <div className={styles['decision-block']}>
          <div className={styles.label}>AI SIGNAL</div>
          <div className={`${styles.pill} ${signal === 'NO TRADE' ? styles.red : styles.green}`}>
            {hasDecision ? signal : '--'}
          </div>
          <div className={styles['sub-value']}>
            Signal Strength
            <br />
            <strong>{hasDecision ? formatNum(confidence) : '--'}</strong>
          </div>
        </div>
        <div className={styles['decision-block']}>
          <div className={styles.label}>EXECUTION DECISION</div>
          <div className={`${styles.pill} ${isRejected ? styles.red : styles.green}`}>
            {hasDecision ? (isRejected ? 'NO TRADE' : signal) : '--'}
          </div>
          <div className={`${styles['sub-value']} ${isRejected ? styles.red : ''}`}>
            {hasDecision && isRejected ? `Rejected by ${decision?.rejectedBy || 'Risk Engine'}` : hasDecision ? '' : '--'}
          </div>
          {layerTag ? <div className={styles['layer-tag']}>{layerTag}</div> : null}
        </div>
      </div>

      {/* 6-COLUMN STATS GRID */}
      <div className={styles['stats-6-grid']}>
        <div className={styles['stat-item']}>
          <div className={styles['s-label']}>PROBABILITY</div>
          <div className={`${styles['s-value']} ${probability != null && probability >= 60 ? styles.green : ''}`}>
            {hasDecision ? formatPct(probability) : '--'}
          </div>
          <div className={styles['stat-bar']}>
            <div className={`${styles.fill} ${styles.green}`} />
          </div>
        </div>
        <div className={styles['stat-item']}>
          <div className={styles['s-label']}>BRAIN SCORE</div>
          <div className={`${styles['s-value']} ${brainScore != null && brainScore >= 70 ? styles.blue : ''}`}>
            {hasDecision ? formatNum(brainScore) : '--'}
          </div>
          <div className={styles['stat-bar']}>
            <div className={`${styles.fill} ${styles.blue}`} />
          </div>
        </div>
        <div className={styles['stat-item']}>
          <div className={styles['s-label']}>CONFIDENCE</div>
          <div className={`${styles['s-value']} ${confidence != null && confidence >= 60 ? styles.purple : ''}`}>
            {hasDecision ? formatPct(confidence) : '--'}
          </div>
          <div className={styles['stat-bar']}>
            <div className={`${styles.fill} ${styles.purple}`} />
          </div>
        </div>
        <div className={styles['stat-item']}>
          <div className={styles['s-label']}>SCANNER</div>
          <div className={`${styles['s-value']} ${scannerScore != null && scannerScore >= 70 ? styles.cyan : ''}`}>
            {hasDecision ? formatNum(scannerScore) : '--'}
          </div>
          <div className={styles['stat-bar']}>
            <div className={`${styles.fill} ${styles.cyan}`} />
          </div>
        </div>
        <div className={styles['stat-item']}>
          <div className={styles['s-label']}>RISK</div>
          <div className={`${styles['s-value']} ${riskUpper === 'FAIL' ? styles.red : riskUpper === 'PASS' ? styles.green : ''}`}>
            {hasDecision ? riskUpper : '--'}
          </div>
          <div className={styles['stat-bar']}>
            <div className={`${styles.fill} ${riskUpper === 'FAIL' ? styles.red : riskUpper === 'PASS' ? styles.green : ''}`} />
          </div>
        </div>
        <div className={styles['stat-item']}>
          <div className={styles['s-label']}>LIQUIDITY</div>
          <div className={`${styles['s-value']} ${liquidityStatus === 'PASS' ? styles.green : liquidityStatus === 'FAIL' ? styles.red : ''}`}>
            {hasDecision ? liquidityStatus : '--'}
          </div>
          <div className={styles['stat-bar']}>
            <div className={`${styles.fill} ${liquidityStatus === 'PASS' ? styles.green : liquidityStatus === 'FAIL' ? styles.red : ''}`} />
          </div>
        </div>
      </div>

      {/* PIPELINE PROGRESS */}
      <div style={{ fontSize: 10, color: '#8b949e', textTransform: 'uppercase', marginTop: 4 }}>
        PIPELINE PROGRESS
      </div>
      <div className={styles['pipeline-container']}>
        <div className={styles['pipeline-steps']}>
          {stages.map(stage => (
            <div key={stage.id} className={styles['pipeline-step']}>
              <div className={stageStatusClass(stage.status)}>{stageSymbol(stage.status)}</div>
              <div className={styles['pipeline-label']}>{stage.label}</div>
            </div>
          ))}
        </div>
        <div className={styles['pipeline-count']}>{hasDecision ? `${completedCount} / ${totalCount}` : '--'}</div>
      </div>

      {/* REJECTION DETAILS */}
      <div className={styles['rejection-details-box']}>
        <div className={styles['rej-header']}>REJECTION DETAILS</div>
        <div className={styles['rej-row-1']}>
          <div className={styles['rej-item']}>
            <div className={styles.label}>Stage</div>
            <div className={`${styles.value} ${styles.red}`}>{decision?.rejectedBy || '--'}</div>
          </div>
          <div className={styles['rej-item']}>
            <div className={styles.label}>Rule</div>
            <div className={`${styles.value} ${styles.red}`}>{decision?.rejectionRule || '--'}</div>
          </div>
          <div className={styles['rej-item']}>
            <div className={styles.label}>Reason</div>
            <div className={`${styles.value} ${styles.red}`}>{decision?.rejectionReason || '--'}</div>
          </div>
        </div>
        <div className={styles['rej-row-2']}>
          <div className={styles['rej-item']}>
            <div className={styles.label}>Trace ID</div>
            <div className={styles.value}>{traceShort(decision?.traceId)}</div>
          </div>
          <div className={styles['rej-item']}>
            <div className={styles.label}>Latency</div>
            <div className={styles.value}>{decision?.latencyMs != null ? `${decision.latencyMs} ms` : '--'}</div>
          </div>
          <div className={styles['rej-item']}>
            <div className={styles.label}>Event</div>
            <div className={styles.value}>{derivedEvent}</div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default React.memo(TradingCockpitCurrentDecision);
```

### File: frontend/src/trading_cockpit/components/CurrentDecision/CurrentDecisionCard.tsx
```tsx
import React from 'react';
import DashboardV2CurrentDecisionCard from '../../../dashboard_v2/components/CurrentDecisionCard';

/**
 * CurrentDecisionCard — Hero widget showing the current trade recommendation.
 *
 * Answers: Should I trade? YES / NO / WAIT / BUY CALL / BUY PUT
 *
 * Reuses the existing Dashboard V2 CurrentDecisionCard component
 * without modification. Single responsibility: current decision.
 */
const CurrentDecisionCard: React.FC = () => {
  return <DashboardV2CurrentDecisionCard />;
};

export default React.memo(CurrentDecisionCard);
```

### File: frontend/src/dashboard_v2/Hooks/useCurrentDecision.ts
```ts
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { getCurrentDecision } from "../Services/dashboardApi";
import { useDashboardRefreshListener } from "./useDashboardRefreshManager";
import { useTradingCockpitStream } from "./useTradingCockpitStream";
import type { CurrentDecisionPayload } from "../Types/currentDecision";

export function useCurrentDecision() {
  const [data, setData] = useState<CurrentDecisionPayload>();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const isMountedRef = useRef(true);

  const stream = useTradingCockpitStream();

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await getCurrentDecision();
      if (!isMountedRef.current) return;
      setData(result);
    } catch (err) {
      if (!isMountedRef.current) return;
      setError(
        err instanceof Error
          ? err.message
          : "Failed to fetch current decision"
      );
    } finally {
      if (isMountedRef.current) setLoading(false);
    }
  }, []);

  // Initial load and periodic refresh via dashboard refresh manager
  useEffect(() => {
    isMountedRef.current = true;
    load();
    return () => {
      isMountedRef.current = false;
    };
  }, [load]);

  useDashboardRefreshListener(load);

  // ── Merge WebSocket events: refresh on pipeline events ──────────
  useEffect(() => {
    if (!stream.connected) return;

    const latest = stream.events.at(-1);
    if (!latest) return;

    const evt = latest.event.toUpperCase();
    if (
      evt.includes("SIGNAL") ||
      evt.includes("RISK") ||
      evt.includes("EXECUTION") ||
      evt.includes("POSITION")
    ) {
      load();
    }
  }, [stream.events, stream.connected, load]);

  return {
    data,
    loading,
    error,
    connected: stream.connected,
    lastUpdated: data?.lastUpdated,
    decisionAge: data?.decisionAgeMs,
    isStale: data?.status === "STALE",
  };
}
```

### File: frontend/src/dashboard_v2/Services/dashboardApi.ts
```ts
/**
 * ===============================================================
 * Dashboard API — consolidated HTTP service for dashboard_v2
 * ===============================================================
 *
 * Single axios instance, single source of endpoint paths.
 *
 * Hooks call these functions; they never know URL paths.
 *
 * Types live in ../Types/ (Dashboard.ts, Portfolio.ts, Broker.ts,
 * Analytics.ts, currentDecision.ts).
 * ===============================================================
 */

import axios from "axios";
import { API_BASE } from "../../config/api";

import type { MarketStatusPayload } from "../Types/Market";
import type { CurrentDecisionPayload } from "../Types/currentDecision";
import type { AnalyticsPayload } from "../Types/analytics";
import type { PortfolioResponse } from "../Types/portfolio";

const api = axios.create({
  baseURL: API_BASE,
  timeout: 10000,
});

// ── Dashboard Header ───────────────────────────────────────────

export async function getDashboardHeader(): Promise<MarketStatusPayload> {
  const resp = await api.get("/api/v1/dashboard/header");
  return resp.data;
}

// ── Dashboard Market ───────────────────────────────────────────
// Add getDashboardMarket() here when the frontend consumes it.

// ── Current Decision ───────────────────────────────────────────

export async function getCurrentDecision(): Promise<CurrentDecisionPayload> {
  const resp = await api.get("/api/v1/scanner/current-decision");
  return resp.data;
}
```

### File: frontend/src/dashboard_v2/Types/currentDecision.ts
```ts
import type { Instrument } from "../../shared/types/instrument";

export interface InstitutionalReason {
    label: string;
    passed: boolean;
}

export interface CurrentDecisionPayload {
    state: string;
    status:
        | "CONNECTING"
        | "OFFLINE"
        | "PROCESSING"
        | "LIVE"
        | "MARKET_CLOSED"
        | "STALE"
        | "ERROR";
    action: string;
    symbol: string;
    probability: number | null;
    confidence: number | null;
    risk: string;
    adaptive: string;
    executionStatus: string;
    institutionalReasons: InstitutionalReason[];
    marketStatus: string;
    signalTimestamp: string | null;
    signalId: string | null;
    rejectedBy: string | null;
    rejectionReason: string | null;
    rejectionRule: string | null;
    traceId: string | null;

    // ── Aggregated runtime fields (owned by backend CurrentDecisionService) ──
    brainScore: number | null;
    scannerScore: number | null;
    liquidity: string;
    eventName: string | null;
    pipeline: Array<{ id: string; label: string; status: string }>;

    // ── Timestamp/freshness fields ──────────────────────────────
    latencyMs?: number;
    decisionAgeMs?: number;
    stateAgeMs?: number;
    lastUpdated?: string;

    // ── Canonical instrument identity (future-proof) ────────────
    instrument?: Instrument;
}
```

## 2) Frontend: Scanner Leaderboard

### File: frontend/src/trading_cockpit/hooks/useScannerLeaderboard.ts
```ts
/**
 * ===============================================================
 * useScannerLeaderboard — Live Scanner Leaderboard hook
 * ===============================================================
 *
 * Provides the strongest live scanner opportunities.
 * Sources data from the WebSocket stream (useTradingCockpitStream).
 *
 * Independent refresh via DashboardRefreshManager.
 * Never blocks other widgets.
 * ===============================================================
 */

import { useMemo, useRef } from 'react';
import { useTradingCockpitStream } from '../../dashboard_v2/Hooks/useTradingCockpitStream';
import type { ScannerCandidate } from '../types/scanner';

export function useScannerLeaderboard(): {
  candidates: ScannerCandidate[];
  loading: boolean;
  error: string | null;
} {
  const snapshot = useTradingCockpitStream();
  const prevSymbolsRef = useRef<Set<string>>(new Set());

  const candidates = useMemo<ScannerCandidate[]>(() => {
    // Unique candidate identity: prefer canonical instrument id, then legacy fields.
    const currentSymbols = new Set(
      snapshot.candidates.map(
        (c) => c.instrumentId || `${c.symbol}-${c.strike}-${c.side}`
      )
    );

    const mapped = snapshot.candidates.map((c, i) => {
      const candidateId = c.instrumentId || `${c.symbol}-${c.strike}-${c.side}`;
      const isNew = !prevSymbolsRef.current.has(candidateId);

return {
        rank: i + 1,
        instrumentId: c.instrumentId,
        symbol: c.symbol,
        assetType: c.side,
        strategy: c.strategy,
        score: parseInt(c.brainScore) || 0,
        probability: parseInt(c.probability) || 0,
        confidence: parseInt(c.brainScore) || 0,
        liquidity: c.liquidity,
        action: c.eligible ? "BUY" : "WAIT",
        strike: c.strike,
        isNew,
        ltp: c.ltp,
        oi: c.oi,
        trend: c.trend,
        strength: c.strength,
      };
    });

    prevSymbolsRef.current = currentSymbols;

    return mapped;
  }, [snapshot.candidates]);

  return {
    candidates,
    loading: !snapshot.connected,
    error: null,
  };
}
```

### File: frontend/src/trading_cockpit/components/Scanner/LiveScannerLeaderboard.tsx
```tsx
/**
 * LiveScannerLeaderboard — Hero widget showing strongest live opportunities.
 *
 * Mirrors the `LIVE SCANNER LEADERBOARD` card markup from tradingcockpitpage.md EXACTLY.
 * Columns: Rank | Instrument | Strategy | Score | Strength | LTP | OI | Trend
 *
 * Every displayed value originates from backend runtime via useScannerLeaderboard().
 * Fields not currently supplied by backend (LTP, OI, Trend, Strength) display '--'.
 */

import React from 'react';
import { useScannerLeaderboard } from '../../hooks/useScannerLeaderboard';
import { useDashboard } from '../../../dashboard_v2/Hooks/useDashboard';
import styles from '../../TradingCockpit.module.css';

// ── Helpers ──────────────────────────────────────────────────

function rankClass(rank: number): string {
  if (rank === 1) return styles['rank-1'];
  if (rank === 2) return styles['rank-2'];
  if (rank === 3) return styles['rank-3'];
  return '';
}

function scoreColor(score: number): string {
  if (score >= 70) return '#58a6ff';
  if (score >= 50) return '#d29922';
  return '#8b949e';
}

function stars(score: number): string {
  const filled = Math.max(0, Math.min(5, Math.round(score / 20)));
  return '★'.repeat(filled) + '☆'.repeat(5 - filled);
}

function strengthLabel(score: number): string {
  if (score >= 80) return 'Very Strong';
  if (score >= 65) return 'Strong';
  if (score >= 50) return 'Moderate';
  return 'Weak';
}

function trendSymbol(trend: string): string {
  if (trend === 'UP' || trend === 'up') return '↑';
  if (trend === 'DOWN' || trend === 'down') return '↓';
  return '--';
}

function trendClass(trend: string): string {
  if (trend === 'UP' || trend === 'up') return styles['trend-up'];
  if (trend === 'DOWN' || trend === 'down') return styles['trend-down'];
  return '';
}

// ── Main Component ───────────────────────────────────────────

const LiveScannerLeaderboard: React.FC = () => {
  const { candidates, loading } = useScannerLeaderboard();
  const dashboard = useDashboard();

  return (
    <div className={styles.card}>
      {/* HEADER */}
      <div className={styles['card-header']}>
        <div>
          <span>LIVE SCANNER LEADERBOARD</span>{' '}
          <span className={`${styles.badge} ${styles.green}`}>LIVE</span>
        </div>
        <div className={styles['scanner-header-right']}>
          {dashboard?.data?.currentTime ?? '--:--:--'}
          {candidates.length > 0 ? (
            <strong>▸ {candidates.length} CANDIDATES</strong>
          ) : (
            <strong>▸ No Data CANDIDATES</strong>
          )}
        </div>
      </div>

      <table className={styles['scanner-table']}>
        <thead>
          <tr>
            <th>RANK</th>
            <th>INSTRUMENT</th>
            <th>STRATEGY</th>
            <th>SCORE</th>
            <th>STRENGTH</th>
            <th>LTP</th>
            <th>OI</th>
            <th>TREND</th>
          </tr>
        </thead>
        <tbody>
          {candidates.length === 0 ? (
            <tr>
              <td
                colSpan={8}
                style={{
                  textAlign: 'center',
                  color: '#8b949e',
                  fontSize: 11,
                  fontWeight: 700,
                  padding: '24px 0',
                }}
              >
                {loading ? 'Connecting to live feed...' : 'No candidates found'}
              </td>
            </tr>
          ) : (
            candidates.map((c) => (
              <tr key={c.instrumentId ?? `${c.symbol}-${c.strike}-${c.rank}`}>
                <td className={rankClass(c.rank)}>{c.rank}</td>
                <td>{c.symbol}{c.strike ? ` ${c.strike} ${c.assetType}` : ''}</td>
                <td>{c.strategy || '--'}</td>
                <td style={{ color: scoreColor(c.score) }}>{c.score != null ? c.score.toFixed(1) : '--'}</td>
                <td>
                  <span className={styles['score-stars']}>{stars(c.score)}</span>{' '}
                  <span style={{ fontSize: 10, color: scoreColor(c.score) }}>{strengthLabel(c.score)}</span>
                </td>
                <td style={{ color: '#d29922' }}>{c.ltp || '--'}</td>
                <td>{c.oi || '--'}</td>
                <td className={trendClass(c.trend || '')}>{trendSymbol(c.trend || '')}</td>
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  );
};

export default React.memo(LiveScannerLeaderboard);
```

## 3) Frontend: Portfolio / Edge / Execution / AI / Health

### File: frontend/src/dashboard_v2/Hooks/usePortfolio.ts
```ts
import { useMemo } from "react";
import type { PortfolioPosition } from "../Types/portfolio";
import { getDashboardPortfolio } from "../Services/dashboardApi";
import { usePolling } from "./usePolling";

export function usePortfolio() {
    const { data, ...rest } = usePolling(getDashboardPortfolio);

    const positions = data?.positions ?? [];
    const hasPositions = positions.length > 0;
    const totalPositionValue = useMemo(
        () => positions.reduce((sum, p) => sum + p.currentPrice * p.quantity, 0),
        [positions],
    );

    return {
        summary: data?.summary ?? null,
        positions,
        loading: rest.isLoading,
        error: rest.error,
        refresh: rest.refresh,
        lastUpdated: data?.timestamp ?? "",
        hasPositions,
        totalPositionValue,
    };
}
```

### File: frontend/src/dashboard_v2/Hooks/useAnalytics.ts
```ts
import { usePolling } from "./usePolling";
import { getDashboardAnalytics } from "../Services/dashboardApi";

export function useAnalytics() {
  return usePolling(getDashboardAnalytics, {
    initialLoading: false,
    errorMessage: "Failed to load analytics",
  });
}
```

### File: frontend/src/dashboard_v2/Hooks/useBrokerStatus.ts
```ts
import { getDashboardBrokerStatus } from "../Services/dashboardApi";
import { usePolling } from "./usePolling";

export function useBrokerStatus(_refreshInterval = 5000) {
  const { data, isLoading, error, refresh } = usePolling(getDashboardBrokerStatus);

  const isConnected = data?.broker?.connected ?? false;
  const pendingOrders = data?.orders?.pending_count ?? 0;
  const rejectedOrders = data?.orders?.rejected_count ?? 0;
  const openPositions = data?.positions?.open_count ?? 0;
  const totalOrders = data?.orders?.total_count ?? 0;
  const sellCount = data?.orders?.sell_count ?? null;
  const executionHealth = data?.orders?.execution_health ?? null;
  const todayOrders = data?.orders?.today_count ?? 0;
  const averageFillTimeMs = data?.performance?.average_fill_time_ms ?? null;

  return {
    status: data,
    loading: isLoading,
    error,
    refresh,
    lastUpdated: data?.timestamp ?? "",
    isConnected,
    pendingOrders,
    rejectedOrders,
    openPositions,
    totalOrders,
    sellCount,
    executionHealth,
    todayOrders,
    averageFillTimeMs,
  };
}
```

### File: frontend/src/trading_cockpit/hooks/useAIReasoning.ts
```ts
import { useCallback, useEffect, useRef, useState } from 'react';
import { getAIReasoning } from '../services/tradingApi';
import { useDashboardRefreshListener } from '../../dashboard_v2/Hooks/useDashboardRefreshManager';
import type { AIReasoning } from '../types/decision';

export function useAIReasoning() {
  const [reasoning, setReasoning] = useState<AIReasoning | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const isMountedRef = useRef(true);
  const hasLoadedOnceRef = useRef(false);

  const refresh = useCallback(async () => {
    if (!isMountedRef.current) return;
    setError(null);
    try {
      const result = await getAIReasoning();
      if (!isMountedRef.current) return;
      setReasoning(prev => prev === result ? prev : result);
      if (!hasLoadedOnceRef.current) {
        setLoading(false);
        hasLoadedOnceRef.current = true;
      }
    } catch (e) {
      if (!isMountedRef.current) return;
      setError(String(e));
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    isMountedRef.current = true;
    refresh();
    return () => { isMountedRef.current = false; };
  }, [refresh]);

  useDashboardRefreshListener(refresh);

  return { data: reasoning, loading, error };
}
```

### File: frontend/src/trading_cockpit/hooks/useSystemHealthRibbon.ts
```ts
import { useCallback, useEffect, useRef, useState } from 'react';
import { getSystemHealth } from '../services/tradingApi';
import { useDashboardRefreshListener } from '../../dashboard_v2/Hooks/useDashboardRefreshManager';

export function useSystemHealthRibbon() {
  const [health, setHealth] = useState(null);
  const [loading, setLoading] = useState(true);
  const isMountedRef = useRef(true);

  const refresh = useCallback(async () => {
    if (!isMountedRef.current) return;
    try {
      const resp = await getSystemHealth();
      if (!isMountedRef.current) return;
      setHealth(resp);
      setLoading(false);
    } catch {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    isMountedRef.current = true;
    refresh();
    return () => { isMountedRef.current = false; };
  }, [refresh]);

  useDashboardRefreshListener(refresh);

  return { health, loading, overall: 'GREEN' };
}
```

## 4) Backend: Portfolio / Analytics / Broker / AI / Monitoring

### File: backend_v2/api/portfolio_router.py
```py
@router.get("/portfolio")
async def get_v2_portfolio(execution_manager: Any = Depends(get_execution_manager)):
    """Unified portfolio payload for the dashboard v2 frontend."""
    summary = _get_summary(execution_manager)
    positions_raw = _get_positions(execution_manager)
    mapped_positions = [_map_position(p) for p in positions_raw]

    portfolio_summary = {
        "equity": summary.get("capital") if summary.get("capital") is not None else 0,
        "cash": summary.get("availableMargin") if summary.get("availableMargin") is not None else 0,
        "dailyPnl": summary.get("dailyPnL") if summary.get("dailyPnL") is not None else 0,
        "totalPnl": summary.get("totalPnl") if summary.get("totalPnl") is not None else 0,
        "realizedPnl": (summary.get("totalPnl") - open_pnl) if summary.get("totalPnl") is not None else None,
        "unrealizedPnl": open_pnl if open_pnl != 0 else None,
        "exposure": summary.get("exposure") if summary.get("exposure") is not None else 0,
        "openPositions": len(mapped_positions),
    }

    return {
        "summary": portfolio_summary,
        "positions": mapped_positions,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
```

### File: backend_v2/api/broker_status_router.py
```py
@router.get("/broker/connection-status")
def broker_connection_status(...):
    """Return a comprehensive broker connection status payload."""
    ...
    total_orders = len(all_orders)
    sell_orders = [o for o in all_orders if str(o.get("transaction_type", "")).upper() == "SELL"]
    sell_count = len(sell_orders)
    filled_orders = [o for o in all_orders if str(o.get("status", "")).upper() in ("COMPLETE", "COMPLETED", "FILLED")]
    execution_health = round((len(filled_orders) / max(len(all_orders), 1)) * 100, 1) if all_orders else None

    return {
        "broker": {...},
        "orders": {
            "today_count": len(today_orders),
            "pending_count": len(pending_orders),
            "rejected_count": len(rejected_orders),
            "total_count": total_orders,
            "sell_count": sell_count,
            "execution_health": execution_health,
        },
        "performance": {
            "average_fill_time_ms": avg_fill_ms,
        },
        ...
    }
```

### File: backend_v2/api/ai_reasoning_router.py
```py
@router.get("/ai/reasoning")
def ai_reasoning(response: Response, explainability_engine=Depends(get_explainability_engine)) -> dict[str, Any] | None:
    decision = current_decision_service.get_current()
    if not decision or decision.get("state") in ("WAITING_FOR_MARKET", "MARKET_CLOSED"):
        response.status_code = 204
        return None
    return explainability_engine.get_current_reasoning(decision)
```

### File: backend_v2/api/monitoring_router.py
```py
@router.get("/monitoring/health")
def platform_health() -> dict[str, Any]:
    """Overall platform health — aggregate of all subsystems."""
    snapshot = service_registry_snapshot()
    ...
    return {
        "status": "ok",
        "overall": {...},
        "runtime": {...},
        "broker": {...},
        "feed": {...},
        "scheduler": {...},
        "eventBus": {...},
        "learning": {...},
        "cpu": {...},
        "memory": {...},
    }
```

## 5) Ownership Summary for the Cockpit Widgets

| Widget | Frontend Hook | Backend API | Backend Owner | Stream / Refresh Source |
|---|---|---|---|---|
| Current Decision | useCurrentDecision | /api/v1/scanner/current-decision | CurrentDecisionService | HTTP + WebSocket refresh |
| Scanner Leaderboard | useScannerLeaderboard | WebSocket /api/v2/ws/bot-log | ScannerManager + EventBus | WebSocket replay/event stream |
| Portfolio Summary | usePortfolio | /api/v2/portfolio | PortfolioManager via execution manager | Polling |
| Winning Edge | useAnalytics | /api/v1/dashboard/analytics | Analytics service | Polling |
| Execution Status | useBrokerStatus | /api/v1/broker/connection-status | BrokerStatusService / OrderRepository | Polling |
| AI Reasoning | useAIReasoning | /api/v1/ai/reasoning | ExplainabilityEngine + CurrentDecisionService | Polling + refresh manager |
| System Health | useSystemHealthRibbon | /api/v1/monitoring/health | MonitoringRouter / runtime observability | Polling + refresh manager |

## 6) Production Ownership Ledger

This is the production-readiness ledger for the cockpit stack. Each row answers the ownership chain the validator is trying to infer:

- Who created the field?
- Who modified it?
- Who published it?
- Who stored it?
- Who served it?
- Who consumed it?
- Which EventBus event updated it?
- Which layer owns it?
- Which service owns it?
- Which API returns it?
- Which hook reads it?
- Which widget displays it?

Ownership categories:
- Runtime-owned: authoritative runtime values from a backend service or event-driven state machine.
- UI-derived: values computed in a hook or component from runtime-owned data for presentation, but not authoritative on their own.
- Display-only formatting: purely visual or formatting-only output such as labels, icons, colors, or CSS classes with no backend semantics.

### 6.1 Current Decision fields

| Field | Ownership category | Created by | Modified by | Published by | Stored by | Served by | Consumed by | EventBus event | Layer | Service | API | Hook | Widget |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| state | Runtime-owned | CurrentDecisionService state machine | CurrentDecisionService on market open / signal / risk / execution / reset events | None (internal runtime state only) | CurrentDecisionService._state | current_decision_router.current_decision() | useCurrentDecision -> TradingCockpitCurrentDecision | None; derived from upstream events | Layer 2 / Layer 7+ | CurrentDecisionService | /api/v1/scanner/current-decision | useCurrentDecision | TradingCockpitCurrentDecision |
| status | Runtime-owned | CurrentDecisionService freshness/state derivation | CurrentDecisionService._derive_status() | None | CurrentDecisionService._state + _last_updated + _stale | current_decision_router.current_decision() | useCurrentDecision -> TradingCockpitCurrentDecision | None; derived from state machine | Layer 2 / Layer 7+ | CurrentDecisionService | /api/v1/scanner/current-decision | useCurrentDecision | TradingCockpitCurrentDecision |
| displaySignalLabel | UI-derived | TradingCockpitCurrentDecision helper getSignal(action) | Component render logic | None | None | None | useCurrentDecision -> TradingCockpitCurrentDecision | None | N/A | N/A | N/A | useCurrentDecision | TradingCockpitCurrentDecision |
| displayTime | Display-only formatting | TradingCockpitCurrentDecision helper formatTime(iso) | Component render logic | None | None | None | useCurrentDecision -> TradingCockpitCurrentDecision | None | N/A | N/A | N/A | useCurrentDecision | TradingCockpitCurrentDecision |
| symbol | Runtime-owned | SignalManager / Layer 7 | CurrentDecisionService._on_signal_generated() and resets on market close/open | SignalManager via SIGNAL_GENERATED_EVENT | CurrentDecisionService._symbol | current_decision_router.current_decision() | useCurrentDecision -> TradingCockpitCurrentDecision | SIGNAL_GENERATED_EVENT | Layer 7 Brain / Signal | CurrentDecisionService (runtime owner); SignalManager (producer) | /api/v1/scanner/current-decision | useCurrentDecision | TradingCockpitCurrentDecision |
| instrument | Runtime-owned | SignalManager / Layer 7 | CurrentDecisionService._on_signal_generated() and _on_probability_updated() | SignalManager via SIGNAL_GENERATED_EVENT | CurrentDecisionService._instrument | current_decision_router.current_decision() | useCurrentDecision -> TradingCockpitCurrentDecision | SIGNAL_GENERATED_EVENT | Layer 7 Brain / Signal | CurrentDecisionService (runtime owner); SignalManager (producer) | /api/v1/scanner/current-decision | useCurrentDecision | TradingCockpitCurrentDecision |
| action | Runtime-owned | SignalManager / Layer 7 | CurrentDecisionService._on_signal_generated() and reset on market close/open | SignalManager via SIGNAL_GENERATED_EVENT | CurrentDecisionService._action | current_decision_router.current_decision() | useCurrentDecision -> TradingCockpitCurrentDecision | SIGNAL_GENERATED_EVENT | Layer 7 Brain / Signal | CurrentDecisionService (runtime owner); SignalManager (producer) | /api/v1/scanner/current-decision | useCurrentDecision | TradingCockpitCurrentDecision |
| probability | Runtime-owned | ProbabilityManager / Layer 6 | CurrentDecisionService._on_probability_updated() and _on_signal_generated() | ProbabilityManager via PROBABILITY_UPDATED_EVENT | CurrentDecisionService._probability | current_decision_router.current_decision() | useCurrentDecision -> TradingCockpitCurrentDecision | PROBABILITY_UPDATED_EVENT | Layer 6 Probability | CurrentDecisionService (runtime owner); ProbabilityManager (producer) | /api/v1/scanner/current-decision | useCurrentDecision | TradingCockpitCurrentDecision |
| confidence | Runtime-owned | ProbabilityManager / Layer 6 | CurrentDecisionService._on_probability_updated() and _on_signal_generated() | ProbabilityManager via PROBABILITY_UPDATED_EVENT | CurrentDecisionService._confidence | current_decision_router.current_decision() | useCurrentDecision -> TradingCockpitCurrentDecision | PROBABILITY_UPDATED_EVENT | Layer 6 Probability | CurrentDecisionService (runtime owner); ProbabilityManager (producer) | /api/v1/scanner/current-decision | useCurrentDecision | TradingCockpitCurrentDecision |
| risk | Runtime-owned | RiskManager / Layer 8 | CurrentDecisionService._on_risk_approved() and _on_risk_blocked() | RiskManager via RISK_APPROVED_EVENT / RISK_BLOCKED_EVENT | CurrentDecisionService._risk_status | current_decision_router.current_decision() | useCurrentDecision -> TradingCockpitCurrentDecision | RISK_APPROVED_EVENT / RISK_BLOCKED_EVENT | Layer 8 Risk | CurrentDecisionService (runtime owner); RiskManager (producer) | /api/v1/scanner/current-decision | useCurrentDecision | TradingCockpitCurrentDecision |
| liquidity | Runtime-owned | LiquidityFilter / Layer 8.5 | CurrentDecisionService._on_liquidity_approved() and _on_liquidity_rejected() | LiquidityFilter via LIQUIDITY_APPROVED_EVENT / LIQUIDITY_REJECTED_EVENT | CurrentDecisionService._liquidity | current_decision_router.current_decision() | useCurrentDecision -> TradingCockpitCurrentDecision | LIQUIDITY_APPROVED_EVENT / LIQUIDITY_REJECTED_EVENT | Layer 8.5 Liquidity | CurrentDecisionService (runtime owner); LiquidityFilter (producer) | /api/v1/scanner/current-decision | useCurrentDecision | TradingCockpitCurrentDecision |
| executionStatus | Runtime-owned | ExecutionManager / Layer 9 | CurrentDecisionService._on_execution_created() and order/execution handlers | ExecutionManager via EXECUTION_CREATED_EVENT | CurrentDecisionService._execution_status | current_decision_router.current_decision() | useCurrentDecision -> TradingCockpitCurrentDecision | EXECUTION_CREATED_EVENT | Layer 9 Execution | CurrentDecisionService (runtime owner); ExecutionManager (producer) | /api/v1/scanner/current-decision | useCurrentDecision | TradingCockpitCurrentDecision |
| brainScore | Runtime-owned | ProbabilityManager / Layer 6 | CurrentDecisionService._on_probability_updated() and _on_signal_generated() | ProbabilityManager via PROBABILITY_UPDATED_EVENT | CurrentDecisionService._brain_score | current_decision_router.current_decision() | useCurrentDecision -> TradingCockpitCurrentDecision | PROBABILITY_UPDATED_EVENT | Layer 6 Probability | CurrentDecisionService (runtime owner); ProbabilityManager (producer) | /api/v1/scanner/current-decision | useCurrentDecision | TradingCockpitCurrentDecision |
| scannerScore | Runtime-owned | ProbabilityManager / Layer 6 | CurrentDecisionService._on_probability_updated() and _on_signal_generated() | ProbabilityManager via PROBABILITY_UPDATED_EVENT | CurrentDecisionService._scanner_score | current_decision_router.current_decision() | useCurrentDecision -> TradingCockpitCurrentDecision | PROBABILITY_UPDATED_EVENT | Layer 6 Probability | CurrentDecisionService (runtime owner); ProbabilityManager (producer) | /api/v1/scanner/current-decision | useCurrentDecision | TradingCockpitCurrentDecision |
| rejectedBy | Runtime-owned | RiskManager / Adaptive / Capital gates | CurrentDecisionService._on_risk_blocked(), _on_adaptive_fail(), _on_capital_rejected() | RiskManager / gate services via RISK_BLOCKED_EVENT / ADAPTIVE_FILTER_FAIL / CAPITAL_REJECTED_EVENT | CurrentDecisionService._rejected_by | current_decision_router.current_decision() | useCurrentDecision -> TradingCockpitCurrentDecision | RISK_BLOCKED_EVENT / ADAPTIVE_FILTER_FAIL / CAPITAL_REJECTED_EVENT | Layer 8 / Layer 19 | CurrentDecisionService (runtime owner); upstream gate services (producer) | /api/v1/scanner/current-decision | useCurrentDecision | TradingCockpitCurrentDecision |
| rejectionRule | Runtime-owned | RiskManager / gate services | CurrentDecisionService._on_risk_blocked() and related gate handlers | RiskManager / gate services via rejection payloads | CurrentDecisionService._rejection_rule | current_decision_router.current_decision() | useCurrentDecision -> TradingCockpitCurrentDecision | RISK_BLOCKED_EVENT / ADAPTIVE_FILTER_FAIL / CAPITAL_REJECTED_EVENT | Layer 8 / Layer 19 | CurrentDecisionService (runtime owner); upstream gate services (producer) | /api/v1/scanner/current-decision | useCurrentDecision | TradingCockpitCurrentDecision |
| rejectionReason | Runtime-owned | RiskManager / gate services | CurrentDecisionService._on_risk_blocked() and related gate handlers | RiskManager / gate services via rejection payloads | CurrentDecisionService._rejection_reason | current_decision_router.current_decision() | useCurrentDecision -> TradingCockpitCurrentDecision | RISK_BLOCKED_EVENT / ADAPTIVE_FILTER_FAIL / CAPITAL_REJECTED_EVENT | Layer 8 / Layer 19 | CurrentDecisionService (runtime owner); upstream gate services (producer) | /api/v1/scanner/current-decision | useCurrentDecision | TradingCockpitCurrentDecision |
| traceId | Runtime-owned | SignalManager / RiskManager | CurrentDecisionService._on_signal_generated() and _on_risk_blocked() | SignalManager / RiskManager in signal/risk payloads | CurrentDecisionService._trace_id | current_decision_router.current_decision() | useCurrentDecision -> TradingCockpitCurrentDecision | SIGNAL_GENERATED_EVENT / RISK_BLOCKED_EVENT | Layer 7 / Layer 8 | CurrentDecisionService (runtime owner); upstream layer producers | /api/v1/scanner/current-decision | useCurrentDecision | TradingCockpitCurrentDecision |
| latencyMs | Runtime-owned | SignalManager / Layer 7 | CurrentDecisionService._on_signal_generated() | SignalManager via SIGNAL_GENERATED_EVENT | CurrentDecisionService._latency_ms | current_decision_router.current_decision() | useCurrentDecision -> TradingCockpitCurrentDecision | SIGNAL_GENERATED_EVENT | Layer 7 Brain / Signal | CurrentDecisionService (runtime owner); SignalManager (producer) | /api/v1/scanner/current-decision | useCurrentDecision | TradingCockpitCurrentDecision |
| pipeline | Runtime-owned | CurrentDecisionService | CurrentDecisionService._build_pipeline() after every state transition | None (derived, not published) | CurrentDecisionService._pipeline | current_decision_router.current_decision() | useCurrentDecision -> TradingCockpitCurrentDecision | None; derived from state machine | Layer 2 / Layer 7+ | CurrentDecisionService | /api/v1/scanner/current-decision | useCurrentDecision | TradingCockpitCurrentDecision |
| lastUpdated | Runtime-owned | CurrentDecisionService | CurrentDecisionService._touch() and expiry/reset logic | None | CurrentDecisionService._last_updated | current_decision_router.current_decision() | useCurrentDecision -> TradingCockpitCurrentDecision | Any upstream event that refreshes the state | Layer 2 / Layer 7+ | CurrentDecisionService | /api/v1/scanner/current-decision | useCurrentDecision | TradingCockpitCurrentDecision |

### 6.2 Scanner, Portfolio, Broker, AI, Health fields

| Field | Ownership category | Created by | Modified by | Published by | Stored by | Served by | Consumed by | EventBus event | Layer | Service | API | Hook | Widget |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| scanner candidate rows | Runtime-owned | ScannerManager / Layer 5 | ScannerManager and bot-log replay pipeline | ScannerManager via SCANNER_CANDIDATE_EVENT | BotLogService / live stream state | /api/v2/ws/bot-log websocket | useTradingCockpitStream -> useScannerLeaderboard -> LiveScannerLeaderboard | SCANNER_CANDIDATE_EVENT | Layer 5 Scanner | ScannerManager (producer); BotLogService (streaming) | /api/v2/ws/bot-log | useScannerLeaderboard | LiveScannerLeaderboard |
| scoreStars | Display-only formatting | LiveScannerLeaderboard helper stars(score) | Component render logic | None | None | None | useScannerLeaderboard -> LiveScannerLeaderboard | None | N/A | N/A | N/A | useScannerLeaderboard | LiveScannerLeaderboard |
| trendIcon | Display-only formatting | LiveScannerLeaderboard helper trendSymbol(trend) | Component render logic | None | None | None | useScannerLeaderboard -> LiveScannerLeaderboard | None | N/A | N/A | N/A | useScannerLeaderboard | LiveScannerLeaderboard |
| portfolio equity / cash / pnl | Runtime-owned | PortfolioManager / Layer 18 | PortfolioManager on portfolio summary updates | PortfolioManager via PORTFOLIO_SUMMARY_EVENT | PortfolioManager / execution context | /api/v2/portfolio | usePortfolio -> PortfolioSummary | PORTFOLIO_SUMMARY_EVENT | Layer 18 Portfolio | PortfolioManager | /api/v2/portfolio | usePortfolio | PortfolioSummary |
| broker connection / order health | Runtime-owned | BrokerStatusService / execution layer | BrokerStatusService on broker/order state changes | None (HTTP snapshot, not EventBus-owned) | BrokerStatusService / order repository | /api/v1/broker/connection-status | useBrokerStatus -> ExecutionStatus | None | Layer 9 Execution | BrokerStatusService | /api/v1/broker/connection-status | useBrokerStatus | ExecutionStatus |
| AI reasoning content | Runtime-owned | ExplainabilityEngine / Layer 16 | ExplainabilityEngine from current-decision context | None (derived explanation payload) | ExplainabilityEngine current reasoning state | /api/v1/ai/reasoning | useAIReasoning -> AIReasoning | SIGNAL_GENERATED_EVENT (context trigger) | Layer 16 Explainability | ExplainabilityEngine + CurrentDecisionService | /api/v1/ai/reasoning | useAIReasoning | AIReasoning |
| system health snapshot | Runtime-owned | MonitoringEngine / runtime observability | MonitoringEngine as subsystems update | None (aggregated HTTP snapshot) | MonitoringEngine / service registry snapshot | /api/v1/monitoring/health | useSystemHealthRibbon -> SystemHealthRibbon | None | Layer 2 Runtime Orchestration | MonitoringEngine | /api/v1/monitoring/health | useSystemHealthRibbon | SystemHealthRibbon |

### 6.3 Ownership rule of thumb

- Backend services own the authoritative field values.
- Frontend hooks only read, normalize, and render what the backend already stores and serves.
- If a field is derived from other fields, it should be marked as derived in the ledger and not treated as independently published.
- If a field is surfaced through a websocket, the websocket stream is the serving channel, while the backend service remains the authoritative producer.

## 7) Key Ownership Notes

- Current decision state is backend-owned and should not be synthesized in the UI.
- Scanner candidates are streamed from the bot-log websocket and merged client-side into a leaderboard view.
- Portfolio, analytics, broker, and monitoring data remain API-backed and should be treated as read-only from the frontend.
- The lifecycle/bootstrap layer wires services into the runtime and provides the dependency container used by the routers.

## 7) Service-by-Service Ownership Matrix

| Service / Area | Primary Owner | Frontend Entry Point | Runtime Source | Ownership Rule |
|---|---|---|---|---|
| Current decision state | CurrentDecisionService | useCurrentDecision | EventBus + current-decision API | Backend-owned; UI reads, does not derive |
| Scanner leaderboard stream | ScannerManager / bot-log websocket path | useTradingCockpitStream / useScannerLeaderboard | WebSocket replay + live bot-log events | Stream-owned; merged in client for leaderboard view |
| Portfolio summary | PortfolioManager via execution manager | usePortfolio | /api/v2/portfolio endpoint | Backend-owned payload; frontend is presentation-only |
| Winning edge / analytics | Analytics service | useAnalytics | /api/v1/dashboard/analytics | Backend-owned analytics snapshot |
| Execution status | BrokerStatusService / order repository | useBrokerStatus | /api/v1/broker/connection-status | Backend-owned execution state |
| AI reasoning | ExplainabilityEngine + CurrentDecisionService | useAIReasoning | /api/v1/ai/reasoning | Depends on current decision context |
| Platform health | MonitoringRouter / runtime observability service | useSystemHealthRibbon | /api/v1/monitoring/health | Backend-owned operational health |
| Dashboard refresh coordination | useDashboardRefreshManager | All polling hooks and stream hooks | Shared refresh event | Cross-widget coordination, not business logic |
| App lifecycle / wiring | Application factory + dependency container | N/A | Startup lifespan + service registry | Bootstrap layer owns runtime registration |

## 8) Field-Level Provenance Table

| Field / Payload | Producer | Consumer | Source Channel | Notes |
|---|---|---|---|---|
| symbol, instrument, action | CurrentDecisionService | TradingCockpitCurrentDecision | Current decision API | authoritative decision payload |
| probability, confidence, brainScore, scannerScore | CurrentDecisionService | Current decision widget | Current decision API | backend-derived scoring values |
| risk, liquidity, pipeline, rejection details | CurrentDecisionService | Current decision widget | Current decision API | reflects runtime gating and failure state |
| state, eventName, lastUpdated | CurrentDecisionService | Current decision widget | Current decision API | lifecycle and event state |
| scanner candidates / leaderboard rows | ScannerManager + event stream | LiveScannerLeaderboard | WebSocket bot-log stream | client merges replay and live events |
| portfolio summary, positions, pnl, exposure | PortfolioManager / execution manager | PortfolioSummary | /api/v2/portfolio | backend-generated summary snapshot |
| analytics metrics and edge values | Analytics service | WinningEdgePanel | dashboard analytics API | read-only UI consumption |
| broker connection, order counts, fill health | BrokerStatusService | ExecutionStatus | broker status API | reflects live broker/order system state |
| reasoning text / explainability output | ExplainabilityEngine | AIReasoning | AI reasoning API | derived from current decision |
| overall health, subsystem status, runtime metrics | MonitoringRouter | SystemHealthRibbon | monitoring health API | backend aggregate health view |
| timestamps and refresh cadence | DashboardRefreshManager / hooks | all widgets | shared refresh listener | orchestration only, not domain data |

## 9) “Who Owns What” Appendix for the Whole Cockpit Stack

| Area | UI Component | Hook / Client Layer | API / Stream | Backend Owner | Ownership Summary |
|---|---|---|---|---|---|
| Layout shell | TradingCockpit | N/A | N/A | UI container only | owns placement and composition |
| Current decision card | TradingCockpitCurrentDecision | useCurrentDecision | /api/v1/scanner/current-decision | CurrentDecisionService | owns the decision state and its display |
| Scanner leaderboard | LiveScannerLeaderboard | useTradingCockpitStream / useScannerLeaderboard | WebSocket bot-log | ScannerManager / event stream | owns the live candidate list and merge logic |
| Portfolio summary | PortfolioSummary | usePortfolio | /api/v2/portfolio | PortfolioManager via execution manager | owns portfolio snapshot presentation |
| Winning edge panel | WinningEdgePanel | useAnalytics | /api/v1/dashboard/analytics | Analytics service | owns edge/analytics values |
| Execution status | ExecutionStatus | useBrokerStatus | /api/v1/broker/connection-status | BrokerStatusService | owns broker/execution health display |
| AI reasoning | AIReasoning | useAIReasoning | /api/v1/ai/reasoning | ExplainabilityEngine | owns reasoning explanation output |
| System health ribbon | SystemHealthRibbon | useSystemHealthRibbon | /api/v1/monitoring/health | MonitoringRouter | owns health and subsystem aggregation |
| Refresh orchestration | shared dashboard widgets | useDashboardRefreshManager | shared refresh event | frontend refresh coordination | owns timing and refresh fan-out |
| Startup/runtime wiring | app bootstrap | dependency container / app factory | lifespan startup | Application factory + service registry | owns service registration and runtime readiness |

### File: backend_v2/api/current_decision_router.py
```py
"""Current decision endpoint — reads live CurrentDecisionService instead of merging caches.

This router returns a single authoritative decision state maintained by
CurrentDecisionService, which subscribes to EventBus events published by
the layer managers (SignalManager, RiskManager, ExecutionManager, etc.)

Contract:
  - Returns *only* what CurrentDecisionService stores.
  - Never reads SignalManager._cache, RiskManager._cache, etc. directly.
  - Stale signals are automatically reset by the timeout checker.

Future enhancement: consider adding a "pipeline" block to the response that
groups state, state_changed_at, decision_age_ms, and state_age_ms for a
pipeline timeline view in the UI. This would be purely additive.
"""

from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter

from backend_v2.core.current_decision_service import current_decision_service

router = APIRouter()


@router.get("/scanner/current-decision")
def current_decision() -> Dict[str, Any]:
    """Return the current decision from CurrentDecisionService.

    State machine values:
      MARKET_CLOSED  → everything "--" or "Market Closed"
      WAITING        → action="WAITING", probability=null, confidence=null
      SCANNING       → action="SCANNING"
      ANALYZING      → action="ANALYZING", probability/confidence available
      SIGNAL_READY   → action="BUY_CALL"/"BUY_PUT", probability/confidence/reasons
      RISK_RUNNING   → risk="RUNNING"
      RISK_PASS      → risk="PASS"
      RISK_FAIL      → risk="FAIL"
      ADAPTIVE_PASS  → adaptive="PASS"
      ADAPTIVE_FAIL  → adaptive="FAIL"
      AUTO_APPROVED  → execution="APPROVED"
      AUTO_BLOCKED   → execution="BLOCKED"
      ORDER_SUBMITTED → execution="ORDER SUBMITTED"
      POSITION_OPEN  → execution="POSITION OPEN"
    """
    return current_decision_service.get_current()
```

### File: backend_v2/core/current_decision_service.py
```py
"""CurrentDecisionService — single source of truth for the current trading decision.

This service maintains a state machine that transitions through the trading
pipeline. It subscribes to existing EventBus events published by the layer
managers and updates its internal state accordingly.

CRITICAL RULES:
  - Never reads from SignalManager._cache, RiskManager._cache, etc. directly.
  - Never invents data — only reflects what layers have published.
  - Resets completely on terminal events (MARKET_CLOSE, POSITION_CLOSED).
  - Is an observer only — layers do not know this service exists.

WORKSTREAM 0 — DATA OWNERSHIP:
  Every field maps to exactly one backend owner, one EventBus producer,
  one API endpoint, one hook, and one UI component. No derived values.
"""

from __future__ import annotations

import asyncio
import logging
import time
from datetime import datetime, timezone
from typing import Any, Callable

from backend_v2.core.event_bus import event_bus
from backend_v2.core.engine_trace import market_session_status

logger = logging.getLogger(__name__)

STATE_MARKET_CLOSED = "MARKET_CLOSED"
STATE_WAITING = "WAITING"
STATE_SCANNING = "SCANNING"
STATE_ANALYZING = "ANALYZING"
STATE_SIGNAL_READY = "SIGNAL_READY"
STATE_RISK_RUNNING = "RISK_RUNNING"
STATE_RISK_PASS = "RISK_PASS"
STATE_RISK_FAIL = "RISK_FAIL"
STATE_ADAPTIVE_PASS = "ADAPTIVE_PASS"
STATE_ADAPTIVE_FAIL = "ADAPTIVE_FAIL"
STATE_AUTO_APPROVED = "AUTO_APPROVED"
STATE_AUTO_BLOCKED = "AUTO_BLOCKED"
STATE_ORDER_SUBMITTED = "ORDER_SUBMITTED"
STATE_POSITION_OPEN = "POSITION_OPEN"
STATE_POSITION_CLOSED = "POSITION_CLOSED"
STATE_STALE = "STALE"

SIGNAL_TIMEOUT_SECONDS = 300
STALE_DISPLAY_SECONDS = 2

PIPELINE_STAGES: list[dict[str, str]] = [
    {"id": "scorer", "label": "Scorer"},
    {"id": "probability", "label": "Probability"},
    {"id": "brain", "label": "Brain"},
    {"id": "signal", "label": "Signal"},
    {"id": "risk", "label": "Risk"},
    {"id": "liquidity", "label": "Liquidity"},
    {"id": "capital", "label": "Capital"},
    {"id": "execution", "label": "Execution"},
    {"id": "broker", "label": "Broker"},
]


class CurrentDecisionService:
    def __init__(self) -> None:
        self._state = STATE_WAITING
        self._symbol: str = "—"
        self._instrument: dict[str, Any] | None = None
        self._action: str | None = "WAITING"
        self._probability: float | None = None
        self._confidence: float | None = None
        self._risk_status: str = "--"
        self._adaptive_status: str = "--"
        self._execution_status: str = "--"
        self._institutional_reasons: list[dict[str, Any]] = []
        self._signal_timestamp: str | None = None
        self._signal_id: str | None = None
        self._market_status: str = "UNKNOWN"
        self._last_event_time: float | None = None
        self._last_updated: datetime | None = None
        self._state_changed_at: datetime = datetime.now(timezone.utc)

        self._rejected_by: str | None = None
        self._rejection_reason: str | None = None
        self._rejection_rule: str | None = None
        self._trace_id: str | None = None
        self._stale: bool = False

        self._brain_score: float | None = None
        self._scanner_score: float | None = None
        self._liquidity: str = "--"
        self._latency_ms: float | None = None
        self._event_name: str | None = None
        self._pipeline: list[dict[str, Any]] = []

        self._subscriptions: dict[str, Callable[..., Any]] = {}
        self._started = False

    def _touch(self) -> None:
        now = datetime.now(timezone.utc)
        self._last_event_time = now.timestamp()
        self._last_updated = now
        self._stale = False

    def _set_state(self, state: str) -> None:
        if self._state != state:
            self._state = state
            self._state_changed_at = datetime.now(timezone.utc)

    def _build_pipeline(self) -> list[dict[str, Any]]:
        from copy import deepcopy

        stages = deepcopy(PIPELINE_STAGES)
        for stage in stages:
            stage["status"] = "waiting"

        if self._scanner_score is not None:
            stages[0]["status"] = "completed"
        if self._probability is not None:
            stages[1]["status"] = "completed"
        if self._brain_score is not None:
            stages[2]["status"] = "completed"
        if self._action in ("BUY_CALL", "BUY_PUT"):
            stages[3]["status"] = "completed"
        elif self._state in (STATE_ANALYZING,):
            stages[3]["status"] = "running"

        if self._risk_status == "PASS":
            stages[4]["status"] = "completed"
        elif self._risk_status == "FAIL":
            stages[4]["status"] = "rejected"
        elif self._risk_status == "RUNNING":
            stages[4]["status"] = "running"

        if self._liquidity == "PASS":
            stages[5]["status"] = "completed"
        elif self._liquidity == "FAIL":
            stages[5]["status"] = "rejected"

        if self._execution_status == "CAPITAL_APPROVED" or self._state in (STATE_ORDER_SUBMITTED, STATE_POSITION_OPEN, STATE_POSITION_CLOSED):
            stages[6]["status"] = "completed"
        elif self._adaptive_status == "FAIL" or self._state == STATE_AUTO_BLOCKED:
            stages[6]["status"] = "rejected"

        if self._state in (STATE_ORDER_SUBMITTED, STATE_POSITION_OPEN, STATE_POSITION_CLOSED):
            stages[7]["status"] = "completed"

        if self._state == STATE_POSITION_OPEN:
            stages[8]["status"] = "completed"

        running_indices = [i for i, s in enumerate(stages) if s["status"] == "running"]
        if not running_indices:
            completed_indices = [i for i, s in enumerate(stages) if s["status"] == "completed"]
            next_waiting = max(completed_indices) + 1 if completed_indices else 0
            if next_waiting < len(stages) and stages[next_waiting]["status"] == "waiting":
                stages[next_waiting]["status"] = "running"

        return stages

    def _normalize_instrument(self, raw: dict[str, Any] | None) -> dict[str, Any] | None:
        if not raw:
            return None

        normalized: dict[str, Any] = {
            "id": raw.get("id"),
            "symbol": raw.get("symbol"),
            "tradingSymbol": raw.get("tradingsymbol") or raw.get("trading_symbol") or raw.get("symbol"),
            "exchange": raw.get("exchange"),
            "segment": raw.get("segment"),
            "instrumentType": raw.get("instrument_type"),
            "assetClass": raw.get("asset_class"),
            "instrumentToken": raw.get("instrument_token"),
            "securityId": raw.get("security_id"),
            "exchangeToken": raw.get("exchange_token"),
            "expiry": raw.get("expiry"),
            "strike": raw.get("strike"),
            "optionType": raw.get("option_type"),
            "lotSize": raw.get("lot_size"),
            "tickSize": raw.get("tick_size"),
            "broker": raw.get("broker"),
            "layer": 3,
        }

        instr_type = (raw.get("instrument_type") or "").upper()
        asset_class = (raw.get("asset_class") or "").upper()
        if "OPTION" in instr_type or "OPTION" in asset_class:
            normalized["layer"] = 3
        elif "FUTURE" in instr_type or "FUTURE" in asset_class:
            normalized["layer"] = 3
        elif "EQUITY" in instr_type or "EQUITY" in asset_class:
            normalized["layer"] = 1

        for key in list(normalized.keys()):
            if normalized[key] is None:
                normalized[key] = ""

        return normalized

    def get_current(self) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        market = market_session_status()

        decision_age_ms: float | None = None
        state_age_ms: float | None = None

        if self._last_updated is not None:
            age_delta = (now - self._last_updated).total_seconds()
            decision_age_ms = round(age_delta * 1000, 2)
        if self._state_changed_at is not None:
            state_delta = (now - self._state_changed_at).total_seconds()
            state_age_ms = round(state_delta * 1000, 2)

        status = self._derive_status()
        normalized_instrument = self._normalize_instrument(self._instrument)
        pipeline = self._build_pipeline()

        if self._state == STATE_WAITING and market["status"] == "CLOSED":
            return {
                "status": status,
                "state": "WAITING_FOR_MARKET",
                "symbol": self._symbol,
                "instrument": normalized_instrument,
                "action": self._action,
                "probability": None,
                "confidence": None,
                "risk": "--",
                "adaptive": "--",
                "executionStatus": "--",
                "executionBadge": "MARKET CLOSED",
                "institutionalReasons": [],
                "marketStatus": "CLOSED",
                "brainScore": None,
                "scannerScore": None,
                "liquidity": "--",
                "latencyMs": None,
                "eventName": None,
                "pipeline": pipeline,
                "laston": "Waiting for live market",
                "nextScan": market.get("next_scan"),
                "signalTimestamp": None,
                "signalId": None,
                "rejectedBy": None,
                "rejectionReason": None,
                "rejectionRule": None,
                "traceId": None,
                "lastUpdated": self._last_updated.isoformat() if self._last_updated else None,
                "decisionAgeMs": decision_age_ms,
                "stateAgeMs": state_age_ms,
            }

        return {
            "status": status,
            "state": self._state,
            "symbol": self._symbol,
            "instrument": normalized_instrument,
            "action": self._action,
            "probability": self._probability,
            "confidence": self._confidence,
            "risk": self._risk_status,
            "adaptive": self._adaptive_status,
            "executionStatus": self._execution_status,
            "executionBadge": self._execution_status,
            "institutionalReasons": self._institutional_reasons,
            "marketStatus": self._market_status,
            "signalTimestamp": self._signal_timestamp,
            "signalId": self._signal_id,
            "rejectedBy": self._rejected_by,
            "rejectionReason": self._rejection_reason,
            "rejectionRule": self._rejection_rule,
            "traceId": self._trace_id,
            "brainScore": self._brain_score,
            "scannerScore": self._scanner_score,
            "liquidity": self._liquidity,
            "latencyMs": self._latency_ms,
            "eventName": self._event_name,
            "pipeline": pipeline,
            "lastUpdated": self._last_updated.isoformat() if self._last_updated else None,
            "decisionAgeMs": decision_age_ms,
            "stateAgeMs": state_age_ms,
        }
```

### File: backend_v2/core/engine_trace.py
```py
"""Passive production pipeline tracing for backend_v2.

The recorder is an observer only. It subscribes to existing EventBus events,
records what the live engines publish, and never publishes events or changes
pipeline decisions.
"""

from __future__ import annotations

import logging
import time
from collections import OrderedDict, defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable
from zoneinfo import ZoneInfo

from backend_v2.core.event_bus import event_bus

logger = logging.getLogger(__name__)

MAX_TRACES = 500
MAX_EVENTS = 5000

STAGE_ORDER = [
    "Market Feed",
    "Scanner",
    "Feature Engineering",
    "Probability Engine",
    "Brain Engine",
    "Liquidity Check",
    "Risk Engine",
    "Adaptive Engine",
    "Decision",
    "Order Manager",
    "Broker",
    "Exchange Fill",
    "Portfolio",
    "Trade Journal",
    "WebSocket",
    "Dashboard V2",
    "Winning Edge",
]

EVENT_STAGE: dict[str, str] = {
    "TICK_UPDATE_EVENT": "Market Feed",
    "OPTION_CHAIN_UPDATED_EVENT": "Scanner",
    "SCANNER_CANDIDATE_EVENT": "Scanner",
    "SCANNER_PROGRESS_EVENT": "Scanner",
    "SCANNER_STAGE_EVENT": "Scanner",
    "SCANNER_REJECT_EVENT": "Scanner",
    "FEATURE_VECTOR_UPDATED_EVENT": "Feature Engineering",
    "PROBABILITY_UPDATED_EVENT": "Probability Engine",
    "PROBABILITY_ENGINE_FAILED": "Probability Engine",
    "SIGNAL_GENERATED_EVENT": "Brain Engine",
    "RISK_ENGINE_INVOKED": "Risk Engine",
    "RISK_APPROVED_EVENT": "Risk Engine",
    "RISK_BLOCKED_EVENT": "Risk Engine",
    "ADAPTIVE_FILTER_PASS": "Adaptive Engine",
    "ADAPTIVE_FILTER_FAIL": "Adaptive Engine",
    "AUTO_TRADING_APPROVED_EVENT": "Decision",
    "AUTO_TRADING_BLOCKED_EVENT": "Decision",
    "ORDER_BUILD_STARTED": "Order Manager",
    "ORDER_VALIDATED": "Order Manager",
    "ORDER_SUBMITTED": "Broker",
    "ORDER_REJECTED": "Broker",
    "ORDER_EXECUTED_EVENT": "Exchange Fill",
    "EXECUTION_CREATED_EVENT": "Portfolio",
    "POSITION_OPENED": "Portfolio",
    "POSITION_CLOSED": "Trade Journal",
    "TRADE_RECORDED": "Trade Journal",
    "EDGE_RECALCULATED": "Winning Edge",
}

OBSERVED_EVENTS = tuple(EVENT_STAGE.keys())


@dataclass
class TraceEvent:
    trace_id: str
    event_type: str
    stage: str
    status: str
    reason: str
    symbol: str
    candidate: dict[str, Any]
    latency_ms: float | None
    timestamp: str
    monotonic_time: float
    skipped_after_failure: bool = False


@dataclass
class TraceState:
    trace_id: str
    candidate_key: str
    created_at: str
    candidate: dict[str, Any] = field(default_factory=dict)
    events: list[TraceEvent] = field(default_factory=list)
    first_failure_stage: str | None = None
    first_failure_reason: str | None = None
    downstream_events_after_failure: list[dict[str, Any]] = field(default_factory=list)


def utc_timestamp() -> str:
    now = datetime.now(timezone.utc)
    return now.strftime("%Y-%m-%dT%H:%M:%S.") + f"{now.microsecond // 1000:03d}Z"


def extract_trace_id(payload: dict[str, Any]) -> str | None:
    metadata = payload.get("metadata")
    values = [
        payload.get("trace_id"),
        payload.get("traceId"),
        payload.get("candidate_id"),
        payload.get("signal_id"),
        metadata.get("trace_id") if isinstance(metadata, dict) else None,
        metadata.get("traceId") if isinstance(metadata, dict) else None,
    ]
    for value in values:
        if value not in (None, ""):
            return str(value)
    return None


class EngineTraceRecorder:
    def __init__(self, max_traces: int = MAX_TRACES, max_events: int = MAX_EVENTS) -> None:
        self.max_traces = max_traces
        self.max_events = max_events
        self._traces: OrderedDict[str, TraceState] = OrderedDict()
        self._key_to_trace_id: dict[str, str] = {}
        self._events: deque[TraceEvent] = deque(maxlen=max_events)
        self._subscriptions: dict[str, Callable[..., Any]] = {}
        self._started = False
        self._sequence = 0
        self._last_error: str | None = None

    def start(self) -> None:
        if self._started:
            return
        for event_type in OBSERVED_EVENTS:
            callback = self._make_callback(event_type)
            event_bus.subscribe(event_type, callback)
            self._subscriptions[event_type] = callback
        self._started = True

    def record_event(self, event_type: str, payload: Any = None) -> TraceEvent | None:
        if event_type not in EVENT_STAGE:
            return None
        data = _as_dict(payload)
        stage = str(data.get("trace_stage") or data.get("stage") or EVENT_STAGE[event_type])
        status = infer_status(event_type, data)
        reason = extract_reason(event_type, data)
        trace = self._resolve_trace(data)
        candidate = candidate_snapshot(data)
        if candidate:
            trace.candidate.update(candidate)

        event = TraceEvent(
            trace_id=trace.trace_id,
            event_type=event_type,
            stage=stage,
            status="SKIPPED" if skipped_after_failure else status,
            reason=f"Downstream event after {trace.first_failure_stage}: {reason}" if skipped_after_failure else reason,
            symbol=str(data.get("symbol") or trace.candidate.get("symbol") or trace.candidate.get("underlying") or "UNKNOWN"),
            candidate=trace.candidate.copy(),
            latency_ms=extract_latency_ms(data),
            timestamp=utc_timestamp(),
            monotonic_time=time.monotonic(),
            skipped_after_failure=skipped_after_failure,
        )
        trace.events.append(event)
        self._events.append(event)

        if status == "FAIL" and trace.first_failure_stage is None:
            trace.first_failure_stage = stage
            trace.first_failure_reason = reason
        elif skipped_after_failure:
            trace.downstream_events_after_failure.append(
                {"event_type": event_type, "stage": stage, "timestamp": event.timestamp, "reason": event.reason}
            )

        return event
```

### File: backend_v2/core/bot_log_events.py
```py
"""Canonical event constants and schema for Bot Run Log.

All events published to the EventBus should use these constants so the
BotLogService can normalize and forward them to the WebSocket clients.
"""

from __future__ import annotations

LAYER_MARKET = "LAYER1"
LAYER_STREAM = "LAYER2"
LAYER_SCANNER = "LAYER3"
LAYER_FEATURES = "LAYER4"
LAYER_INSTITUTIONAL = "LAYER5"
LAYER_PROBABILITY = "LAYER6"
LAYER_BRAIN = "LAYER7"
LAYER_RISK = "LAYER8"
LAYER_LIQUIDITY = "LAYER8_5"
LAYER_EXECUTION = "LAYER9"
LAYER_PORTFOLIO = "LAYER18"
LAYER_LEARNING = "LAYER14"
LAYER_SYSTEM = "SYSTEM"

LEVEL_INFO = "INFO"
LEVEL_SUCCESS = "SUCCESS"
LEVEL_WARNING = "WARNING"
LEVEL_ERROR = "ERROR"

MARKET_OPEN = "MARKET_OPEN"
MARKET_CLOSE = "MARKET_CLOSE"
MARKET_CONNECTED = "MARKET_CONNECTED"
WEBSOCKET_CONNECTED = "WEBSOCKET_CONNECTED"
TICK_UPDATE_EVENT = "TICK_UPDATE_EVENT"

SCAN_STARTED = "SCAN_STARTED"
OPTION_CHAIN_DOWNLOADED = "OPTION_CHAIN_DOWNLOADED"
SCAN_COMPLETED = "SCAN_COMPLETED"
SCANNER_CANDIDATE_EVENT = "SCANNER_CANDIDATE_EVENT"
SCANNER_PROGRESS_EVENT = "SCANNER_PROGRESS_EVENT"
SCANNER_STAGE_EVENT = "SCANNER_STAGE_EVENT"
SCANNER_REJECT_EVENT = "SCANNER_REJECT_EVENT"

FEATURES_COMPUTED = "FEATURES_COMPUTED"
FEATURE_VECTOR_UPDATED_EVENT = "FEATURE_VECTOR_UPDATED_EVENT"

PCR_COMPUTED = "PCR_COMPUTED"
MAX_PAIN_COMPUTED = "MAX_PAIN_COMPUTED"
GAMMA_COMPUTED = "GAMMA_COMPUTED"
OI_BUILDUP_COMPUTED = "OI_BUILDUP_COMPUTED"
OPTION_CHAIN_UPDATED_EVENT = "OPTION_CHAIN_UPDATED_EVENT"

PROBABILITY_UPDATED_EVENT = "PROBABILITY_UPDATED_EVENT"
PROBABILITY_ENGINE_FAILED = "PROBABILITY_ENGINE_FAILED"

SIGNAL_GENERATED_EVENT = "SIGNAL_GENERATED_EVENT"

RISK_ENGINE_INVOKED = "RISK_ENGINE_INVOKED"
RISK_APPROVED_EVENT = "RISK_APPROVED_EVENT"
RISK_BLOCKED_EVENT = "RISK_BLOCKED_EVENT"
ADAPTIVE_FILTER_PASS = "ADAPTIVE_FILTER_PASS"
ADAPTIVE_FILTER_FAIL = "ADAPTIVE_FILTER_FAIL"

AUTO_TRADING_APPROVED_EVENT = "AUTO_TRADING_APPROVED_EVENT"
AUTO_TRADING_BLOCKED_EVENT = "AUTO_TRADING_BLOCKED_EVENT"

ORDER_BUILD_STARTED = "ORDER_BUILD_STARTED"
ORDER_VALIDATED = "ORDER_VALIDATED"
ORDER_SUBMITTED = "ORDER_SUBMITTED"
ORDER_REJECTED = "ORDER_REJECTED"
ORDER_EXECUTED_EVENT = "ORDER_EXECUTED_EVENT"
EXECUTION_CREATED_EVENT = "EXECUTION_CREATED_EVENT"
POSITION_OPENED = "POSITION_OPENED"
TRAILING_SL_UPDATED = "TRAILING_SL_UPDATED"
STOPLOSS_HIT = "STOPLOSS_HIT"
TARGET_HIT = "TARGET_HIT"
POSITION_CLOSED = "POSITION_CLOSED"

TRADE_RECORDED = "TRADE_RECORDED"
MODEL_UPDATED = "MODEL_UPDATED"
EDGE_RECALCULATED = "EDGE_RECALCULATED"

SYSTEM_HEARTBEAT = "SYSTEM_HEARTBEAT"

LIQUIDITY_CHECKED_EVENT = "LIQUIDITY_CHECKED_EVENT"
LIQUIDITY_APPROVED_EVENT = "LIQUIDITY_APPROVED_EVENT"
LIQUIDITY_REJECTED_EVENT = "LIQUIDITY_REJECTED_EVENT"

CAPITAL_ALLOCATED_EVENT = "CAPITAL_ALLOCATED_EVENT"
CAPITAL_REJECTED_EVENT = "CAPITAL_REJECTED_EVENT"
```

## 4) Backend: Scanner Leaderboard

### File: backend_v2/api/scanner_router.py
```py
from __future__ import annotations

import inspect
import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from backend_v2.core.dependencies import get_scanner_manager
from . import scanner_mapper

logger = logging.getLogger(__name__)

router = APIRouter()


def _invoke_scanner_method(scanner_manager: Any, method_name: str, *args: Any, **kwargs: Any) -> Any:
    """Invoke a method on the scanner manager, adapting to its signature.

    If the method expects no arguments, call it without any.
    If it expects one argument, call it with the first positional argument (if provided) or None.
    Otherwise, call it with the given arguments.
    """
    method = getattr(scanner_manager, method_name, None)
    if not callable(method):
        raise AttributeError(f"Scanner manager does not provide {method_name}")

    sig = inspect.signature(method)
    param_count = len(sig.parameters)

    if param_count == 0:
        return method()

    if param_count == 1:
        if args:
            return method(args[0])
        first_param = next(iter(sig.parameters.values()))
        if first_param.default != inspect.Parameter.empty:
            return method()
        return method(None)

    return method(*args, **kwargs)


@router.post("/scanner/start")
def scanner_start(scanner_manager: Any = Depends(get_scanner_manager)) -> dict[str, Any]:
    try:
        return scanner_mapper.map_scanner_status(_invoke_scanner_method(scanner_manager, "start"))
    except Exception as exc:
        logger.exception("Scanner start failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/scanner/stop")
def scanner_stop(scanner_manager: Any = Depends(get_scanner_manager)) -> dict[str, Any]:
    try:
        return scanner_mapper.map_scanner_status(_invoke_scanner_method(scanner_manager, "stop"))
    except Exception as exc:
        logger.exception("Scanner stop failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/scanner/status")
def scanner_status(scanner_manager: Any = Depends(get_scanner_manager)) -> dict[str, Any]:
    try:
        return scanner_mapper.map_scanner_status(scanner_manager.get_status())
    except Exception:
        logger.exception("Scanner status endpoint failed, returning fallback")
        return scanner_mapper.map_scanner_status({"running": False, "status": "UNAVAILABLE"})


@router.get("/scanner/history")
def scanner_history(scanner_manager: Any = Depends(get_scanner_manager)) -> dict[str, Any]:
    try:
        return scanner_mapper.map_scanner_history(scanner_manager.get_history())
    except Exception as exc:
        logger.exception("Scanner history endpoint failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/scanner/results")
def scanner_results(scanner_manager: Any = Depends(get_scanner_manager)) -> dict[str, Any]:
    try:
        return scanner_mapper.map_scanner_results(scanner_manager.get_results())
    except Exception as exc:
        logger.exception("Scanner results endpoint failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/scanner/candidates")
def scanner_candidates(scanner_manager: Any = Depends(get_scanner_manager)) -> dict[str, Any]:
    try:
        logger.debug("Scanner endpoint manager id=%s", id(scanner_manager))
        return scanner_mapper.map_scanner_candidates(scanner_manager.get_candidates())
    except Exception as exc:
        logger.exception("Scanner candidates endpoint failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc
```

### File: backend_v2/layer5_scanners/scanner_manager.py
```py
from __future__ import annotations

import time
import uuid
from collections import deque
from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
from typing import Any

from backend_v2.core.contracts import Instrument, ScannerCandidate
from backend_v2.core.event_bus import event_bus
from backend_v2.core.pipeline_logger import PipelineLogger
from backend_v2.core import pipeline_events as events
from backend_v2.core.logger import get_logger
from backend_v2.core.trace_id_service import trace_id_service
from backend_v2.layer1_market.market_status_service import market_status_service
from backend_v2.layer1_market.market_state import LIVE_QUOTES

from .candidate_ranker import CandidateRanker
from .scanner_registry import ScannerRegistry
from .scanner_enhancer import ScannerEnhancer

logger = get_logger(__name__)


class ScannerManager:
    """Coordinate Layer 5 scanner execution.

    Layer 5 emits only scanner-owned events:
      - SCANNER_PROGRESS_EVENT
      - SCANNER_STAGE_EVENT
      - SCANNER_REJECT_EVENT
      - SCANNER_CANDIDATE_EVENT

    It must not emit downstream probability/signal/risk/execution events.
    """

    def __init__(self, bus: Any = None, registry: ScannerRegistry | None = None, ranker: CandidateRanker | None = None, enhancer: ScannerEnhancer | None = None) -> None:
        self.bus = bus or event_bus
        self.registry = registry or ScannerRegistry()
        self.ranker = ranker or CandidateRanker()
        self.enhancer = enhancer or ScannerEnhancer()

        self._initialized = False
        self._running = False
        self._event_count = 0
        self._scan_count = 0
        self._candidate_count = 0
        self._filtered_count = 0
        self._published_count = 0
        self._last_payload: dict[str, Any] | None = None
        self._last_symbol_received: str | None = None
        self._last_timestamp_received: str | None = None
        self._history: list[dict[str, Any]] = []
        self._results: list[dict[str, Any]] = []
        self._candidates: dict[str, dict[str, Any]] = {}
        self._diagnostic_rejections: list[dict[str, Any]] = []
        self._scanner_rejections: list[dict[str, Any]] = []
        self._diagnostic_watchlist: list[dict[str, Any]] = []
        self._diagnostic_tradeable: list[dict[str, Any]] = []
        self._last_decision_tree: list[dict[str, Any]] = []
        self._scanner_event_history: deque[dict[str, Any]] = deque(maxlen=5000)

    def start(self, scanner_id: str | None = None) -> bool:
        try:
            self.initialize()
            self._running = True
            logger.info("ScannerManager.start() activated Layer 5 runtime")
            return True
        except Exception as exc:
            logger.exception("ScannerManager.start() failed: %s", exc)
            return False

    def stop(self, scanner_id: str | None = None) -> bool:
        try:
            self._running = False
            logger.info("ScannerManager.stop() deactivated Layer 5 runtime")
            return True
        except Exception as exc:
            logger.exception("ScannerManager.stop() failed: %s", exc)
            return False

    def get_candidates(self) -> list[dict[str, Any]]:
        return list(self._candidates.values())

    def _publish_candidate_event(self, candidate: dict[str, Any], vector: dict[str, Any], pipeline_trace_id: str, candidate_id: str, underlying_metadata: dict[str, Any], feature_metadata: dict[str, Any], decision_tree: list[dict[str, Any]], data_validation_start: float) -> None:
        """Publish a single SCANNER_CANDIDATE_EVENT."""
        metadata = candidate.get("metadata", {})
        instrument = self._build_instrument(candidate, vector, underlying_metadata)

        scanner_id = metadata.get("scanner_id")
        scanner_name = metadata.get("scanner_name")

        score = float(candidate.get("score", 0.0) or 0.0)

        trading_symbol = instrument.get("trading_symbol") or instrument.get("symbol") or "UNKNOWN"
        live_quote = LIVE_QUOTES.get(trading_symbol) or LIVE_QUOTES.get(instrument.get("token")) or {}
        if not isinstance(live_quote, dict):
            live_quote = {}
        ltp = live_quote.get("ltp") if live_quote.get("ltp") not in (None, 0) else "--"
        oi = live_quote.get("oi") if live_quote.get("oi") not in (None, 0) else "--"

        trend = None
        if isinstance(feature_metadata, dict):
            trend = feature_metadata.get("trend")
        if trend is None and isinstance(vector, dict):
            trend = vector.get("trend")
        if trend is None:
            trend = "--"

        strength_label = candidate.get("strength_label") or "--"

        payload_event = {
            "candidate_id": candidate_id,
            "instrument": instrument,
            "scanner": {
                "id": scanner_id,
                "name": scanner_name,
            },
            "ltp": ltp,
            "oi": oi,
            "trend": trend,
            "strength_label": strength_label,
            "scanner_id": scanner_id,
            "scanner_name": scanner_name,
            "score": score,
            "scanner_score": score,
            "metadata": {
                **metadata,
                "pattern_boost": candidate.get("pattern_boost", 0.0),
                "risk_reduction": candidate.get("risk_reduction", 0.0),
                "contribution_weight": candidate.get("contribution_weight", 1.0),
                "patterns": candidate.get("patterns", []),
                "risks": candidate.get("risks", []),
            },
            "symbol": instrument.get("symbol", "UNKNOWN"),
            "reason": candidate.get("reason"),
            "enhancement": candidate.get("enhancement_explanation"),
            "trace_id": pipeline_trace_id,
            "latency_ms": round((time.perf_counter() - data_validation_start) * 1000.0, 3),
            "underlying_metadata": underlying_metadata,
            "feature_metadata": feature_metadata,
            "decision_tree": decision_tree,
        }

        self.bus.publish_threadsafe("SCANNER_CANDIDATE_EVENT", payload_event)
        self._published_count += 1
        self._candidates[candidate_id] = payload_event
        self._results.append({"symbol": payload_event["symbol"], "score": payload_event["score"], "signal": True})
        self._history.append({"symbol": payload_event["symbol"], "score": payload_event["score"], "reason": candidate.get("reason")})
```

### File: backend_v2/api/websocket_compat.py
```py
@router.websocket("/api/v1/ws/scanner")
async def scanner_stream_v1(websocket: WebSocket) -> None:
    # Scanner stream: Layer5-owned events only.
    await adapter.handle_connection(
        websocket,
        "scanner",
        [
            "SCANNER_PROGRESS_EVENT",
            "SCANNER_STAGE_EVENT",
            "SCANNER_REJECT_EVENT",
            "SCANNER_CANDIDATE_EVENT",
        ],
    )
```

## 5) Notes

- A dedicated backend file named current_decision_state.py was not present in the current workspace snapshot.
- The current decision schema is represented in the frontend payload interface in frontend/src/dashboard_v2/Types/currentDecision.ts and populated by backend_v2/core/current_decision_service.py.
- The scanner leaderboard is fed by the scanner websocket stream and the SCANNER_CANDIDATE_EVENT publisher in backend_v2/layer5_scanners/scanner_manager.py.
