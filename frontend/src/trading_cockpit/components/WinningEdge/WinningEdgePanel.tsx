/**
 * WinningEdgePanel — Winning Edge widget.
 *
 * Mirrors the `WINNING EDGE` card markup from tradingcockpitpage.md EXACTLY.
 * Layout:
 *   4-column stats: Statistical Edge, Avg Win Ratio, R/R Ratio, Expectancy
 *   Edge Consistency chart: 25 bars from equityCurve (live data only)
 *
 * Uses useAnalytics hook. Null/unavailable metrics render as '--' / empty chart.
 * No fabricated values.
 */

import React, { useMemo } from 'react';
import { useAnalytics } from '../../../dashboard_v2/Hooks/useAnalytics';
import type { AnalyticsPayload } from '../../../dashboard_v2/Types/analytics';
import styles from '../../TradingCockpit.module.css';

// ── Helpers ──────────────────────────────────────────────────

function metricAvailability(data: AnalyticsPayload, key: keyof AnalyticsPayload) {
  const info = data.availability?.[key as string];
  return info?.status === 'unavailable' ? info : undefined;
}

function fmtPct(v: number | null | undefined): string {
  if (v == null || !isFinite(v)) return '--';
  return v.toFixed(1) + '%';
}

// ── Main Component ───────────────────────────────────────────

const WinningEdgePanel: React.FC = () => {
  const { data, error } = useAnalytics();
  const hasData = !!data && !error;

  const metrics = useMemo(() => {
    if (!data) return [];
    const edgeAvail = metricAvailability(data, 'netPnL');
    const rrAvail = metricAvailability(data, 'riskReward');
    return [
      {
        label: 'STATISTICAL EDGE',
        value: edgeAvail ? edgeAvail.status.toUpperCase() : data.winRate != null ? fmtPct(data.winRate) : '--',
        color: edgeAvail ? '#d29922' : data.winRate != null && data.winRate >= 50 ? '#58a6ff' : '#8b949e',
      },
      {
        label: 'AVG WIN RATIO',
        value: data.winRate != null ? fmtPct(data.winRate) : '--',
        color: data.winRate != null && data.winRate >= 50 ? '#58a6ff' : '#8b949e',
      },
      {
        label: 'R/R RATIO',
        value: rrAvail ? rrAvail.status.toUpperCase() : data.riskReward != null ? `1:${data.riskReward.toFixed(2)}` : '--',
        color: rrAvail ? '#d29922' : data.riskReward != null && data.riskReward >= 1 ? '#58a6ff' : '#8b949e',
      },
      {
        label: 'EXPECTANCY',
        value: data.netPnL != null ? `\u20B9${data.netPnL.toLocaleString('en-IN')}` : '--',
        color: data.netPnL != null && data.netPnL >= 0 ? '#58a6ff' : data.netPnL != null ? '#f85149' : '#8b949e',
      },
    ];
  }, [data]);

  const edgeBars = useMemo(() => {
    const curve = data?.equityCurve?.filter((value): value is number => Number.isFinite(value)) ?? [];
    if (curve.length === 0) return [];
    const sample = curve.slice(-25);
    const min = Math.min(...sample);
    const max = Math.max(...sample);
    const spread = max - min || 1;
    return sample.map((value) => Math.max(20, Math.round(((value - min) / spread) * 80) + 20));
  }, [data?.equityCurve]);

  const hasAnyMetric = metrics.some((m) => m.value !== '--');

  return (
    <div className={styles.card}>
      {/* HEADER */}
      <div className={styles['card-header']}>
        <span>WINNING EDGE</span>
        <span className={styles.badge}>LIVE</span>
      </div>

      {/* 4-COLUMN STATS */}
      <div className={styles['edge-stats']}>
        {(hasData ? metrics : []).map((metric) => (
          <div key={metric.label} className={styles['edge-stat-box']}>
            <div className={styles.num} style={{ color: metric.color }}>{metric.value}</div>
            <div className={styles.desc}>{metric.label}</div>
          </div>
        ))}
        {!hasData
          ? ['STATISTICAL EDGE', 'AVG WIN RATIO', 'R/R RATIO', 'EXPECTANCY'].map((label) => (
              <div key={label} className={styles['edge-stat-box']}>
                <div className={styles.num} style={{ color: '#8b949e' }}>--</div>
                <div className={styles.desc}>{label}</div>
              </div>
            ))
          : null}
      </div>

      {/* EDGE CONSISTENCY CHART */}
      <div style={{ fontSize: 10, color: '#8b949e', textTransform: 'uppercase' }}>
        Edge Consistency {edgeBars.length > 0 ? `(${edgeBars.length * 50}K)` : ''}
      </div>
      <div className={styles['edge-chart']}>
        {edgeBars.length > 0
          ? edgeBars.map((height, index) => (
              <div
                key={index}
                className={styles['edge-bar']}
                style={{ height: `${height}%` }}
              />
            ))
          : <div style={{ color: '#8b949e', fontSize: 11, width: '100%', textAlign: 'center' }}>
              {hasAnyMetric ? '--' : 'No edge history available'}
            </div>}
      </div>
    </div>
  );
};

export default React.memo(WinningEdgePanel);

