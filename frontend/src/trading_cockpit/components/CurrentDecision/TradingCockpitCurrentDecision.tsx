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

