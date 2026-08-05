/**
 * AIReasoning — AI Reasoning widget.
 *
 * Mirrors the `AI REASONING` card markup from tradingcockpitpage.md EXACTLY.
 * Layout:
 *   Header: "AI REASONING" + LIVE badge
 *   6-box grid: Market Context | Why This Signal | Risk View | Liquidity Check |
 *               Execution Readiness | Confidence
 *   Purple left border accent
 *
 * Every displayed value originates from backend ExplainabilityEngine via useAIReasoning().
 * No hardcoded values. Live data only.
 */

import React from 'react';
import { useAIReasoning } from '../../hooks/useAIReasoning';
import styles from '../../TradingCockpit.module.css';

// ── Helpers ──────────────────────────────────────────────────

function fmt(value: string | null | undefined): string {
  return value && value.trim() ? value : '--';
}

function fmtPct(value: number | null | undefined): string {
  if (value == null || !Number.isFinite(value)) return '--';
  return value.toFixed(1) + '%';
}

function firstReason(reasons: string[], scannerExplanation: string | null | undefined): string {
  if (reasons && reasons.length > 0) return reasons[0];
  return fmt(scannerExplanation);
}

// ── Main Component ───────────────────────────────────────────

const AIReasoning: React.FC = () => {
  const { data, loading } = useAIReasoning();

  const marketContext = loading ? '--' : fmt(data?.state);
  const whyThisSignal = loading ? '--' : firstReason(data?.reasons ?? [], data?.scanner_explanation);
  const riskView = loading ? '--' : fmt(data?.risk);
  const riskColor = data?.risk === 'PASS' ? '#3fb950' : data?.risk === 'FAIL' ? '#f85149' : undefined;
  const executionReadiness = loading ? '--' : fmt(data?.execution_explanation);
  const confidence = loading ? '--' : fmtPct(data?.confidence);
  const confidenceColor = data?.confidence != null ? '#3fb950' : undefined;

  return (
    <div className={styles.card} style={{ borderLeft: '3px solid #bc8cff' }}>
      {/* HEADER */}
      <div className={styles['card-header']}>
        <span>AI REASONING</span>
        <span className={styles.badge}>LIVE</span>
      </div>

      {/* 6-BOX GRID */}
      <div className={styles['ai-grid']}>
        <div className={styles['ai-box']}>
          <div className={styles['ai-title']}>Market Context</div>
          <div className={styles['ai-val']} title={marketContext}>{marketContext}</div>
        </div>
        <div className={styles['ai-box']}>
          <div className={styles['ai-title']}>Why This Signal</div>
          <div className={styles['ai-val']} title={whyThisSignal}>{whyThisSignal}</div>
        </div>
        <div className={styles['ai-box']}>
          <div className={styles['ai-title']}>Risk View</div>
          <div className={styles['ai-val']} style={riskColor ? { color: riskColor } : undefined} title={riskView}>{riskView}</div>
        </div>
        <div className={styles['ai-box']}>
          <div className={styles['ai-title']}>Liquidity Check</div>
          <div className={styles['ai-val']}>--</div>
        </div>
        <div className={styles['ai-box']}>
          <div className={styles['ai-title']}>Execution Readiness</div>
          <div className={styles['ai-val']} title={executionReadiness}>{executionReadiness}</div>
        </div>
        <div className={styles['ai-box']}>
          <div className={styles['ai-title']}>Confidence</div>
          <div className={styles['ai-val']} style={confidenceColor ? { color: confidenceColor } : undefined}>
            {confidence}
          </div>
        </div>
      </div>
    </div>
  );
};

export default React.memo(AIReasoning);

