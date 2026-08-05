/**
 * PortfolioSummary — Portfolio overview widget.
 *
 * Mirrors the `PORTFOLIO SUMMARY` card markup from tradingcockpitpage.md EXACTLY.
 * Layout:
 *   4-column grid: Net Capital, Day P&L, Open Positions, Utilized Margin
 *   Below: Realized P&L | Unrealized P&L
 *   Total P&L full-width row
 *
 * Uses usePortfolio hook from DashboardV2 shared hooks.
 * No hardcoded defaults. Live data only.
 */

import React from 'react';
import { usePortfolio } from '../../../dashboard_v2/Hooks/usePortfolio';
import styles from '../../TradingCockpit.module.css';

// ── Metric helpers ───────────────────────────────────────────

function formatCurrency(v: number | null | undefined, signed = false): string {
  if (v == null || !isFinite(v)) return '--';
  const sign = signed && v > 0 ? '+' : '';
  return sign + '\u20B9' + v.toLocaleString('en-IN');
}

function pnlClass(v: number | null | undefined): string {
  if (v == null) return '';
  return v >= 0 ? styles.green : '';
}

// ── Main Component ───────────────────────────────────────────

const PortfolioSummary: React.FC = () => {
  const { summary, error } = usePortfolio();
  const hasData = !!summary && !error;

  const equity = summary?.equity ?? null;
  const dayPnl = summary?.dailyPnl ?? null;
  const openPos = summary?.openPositions ?? 0;
  const exposure = summary?.exposure ?? null;
  const realizedPnl = summary?.realizedPnl ?? null;
  const unrealizedPnl = summary?.unrealizedPnl ?? null;
  const totalPnl = summary?.totalPnl ?? null;

  return (
    <div className={styles.card}>
      {/* HEADER */}
      <div className={styles['card-header']}>
        <span>PORTFOLIO SUMMARY</span>
        <span className={styles.badge}>LIVE</span>
      </div>

      {/* 4-COLUMN GRID */}
      <div className={styles['portfolio-grid']}>
        <div className={styles['p-item']}>
          <div className={styles['p-val']}>{hasData ? formatCurrency(equity) : '--'}</div>
          <div className={styles['p-label']}>NET CAPITAL</div>
        </div>
        <div className={styles['p-item']}>
          <div className={`${styles['p-val']} ${pnlClass(dayPnl)}`}>
            {hasData ? formatCurrency(dayPnl, true) : '--'}
          </div>
          <div className={styles['p-label']}>DAY P&L</div>
        </div>
        <div className={styles['p-item']}>
          <div className={styles['p-val']}>{hasData ? String(openPos) : '--'}</div>
          <div className={styles['p-label']}>OPEN POSITIONS</div>
        </div>
        <div className={styles['p-item']}>
          <div className={styles['p-val']}>{hasData ? formatCurrency(exposure) : '--'}</div>
          <div className={styles['p-label']}>UTILIZED MARGIN</div>
        </div>
      </div>

      {/* P&L BREAKDOWN */}
      <div className={styles['pnl-grid']}>
        <div className={styles['pnl-box']}>
          <span className={styles.label}>REALIZED P&L</span>
          <span style={{ fontWeight: 600, color: realizedPnl != null && realizedPnl >= 0 ? '#3fb950' : '#f85149' }}>
            {hasData ? formatCurrency(realizedPnl, true) : '--'}
          </span>
        </div>
        <div className={styles['pnl-box']}>
          <span className={styles.label}>UNREALIZED P&L</span>
          <span style={{ fontWeight: 600, color: unrealizedPnl != null && unrealizedPnl >= 0 ? '#3fb950' : '#f85149' }}>
            {hasData ? formatCurrency(unrealizedPnl, true) : '--'}
          </span>
        </div>
        <div
          className={styles['pnl-box']}
          style={{
            gridColumn: '1 / -1',
            flexDirection: 'row',
            justifyContent: 'space-between',
            alignItems: 'center',
          }}
        >
          <span className={styles.label}>TOTAL P&L</span>
          <span style={{ fontWeight: 600, color: totalPnl != null && totalPnl >= 0 ? '#3fb950' : '#f85149' }}>
            {hasData ? formatCurrency(totalPnl, true) : '--'}
          </span>
        </div>
      </div>
    </div>
  );
};

export default React.memo(PortfolioSummary);

