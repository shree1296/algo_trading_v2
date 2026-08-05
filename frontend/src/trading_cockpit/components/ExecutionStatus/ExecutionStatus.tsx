/**
 * ExecutionStatus — Execution status widget for Trading Cockpit.
 *
 * Mirrors the `EXECUTION STATUS` card markup from tradingcockpitpage.md EXACTLY.
 * Layout:
 *   4-column grid: Broker, Orders, Positions, Execution Health
 *   Order details table: Orders | Today | Sell | Rejected | Pending | Avg Fill Time
 *   Red right border accent
 *
 * Uses existing useBrokerStatus hook — no new API.
 * No hardcoded defaults. Live data only.
 * Fields not supplied by backend (Sell count, Execution Health) display '--'.
 */

import React from 'react';
import { useBrokerStatus } from '../../../dashboard_v2/Hooks/useBrokerStatus';
import styles from '../../TradingCockpit.module.css';

// ── Main Component ───────────────────────────────────────────

const ExecutionStatus: React.FC = () => {
  const {
    isConnected,
    pendingOrders,
    rejectedOrders,
    openPositions,
    totalOrders,
    sellCount,
    executionHealth,
    todayOrders,
    averageFillTimeMs,
  } = useBrokerStatus();

  const brokerLabel = isConnected ? 'ACTIVE' : 'DISCONNECTED';
  const brokerColorClass = isConnected ? styles.yellow : styles.red;
  const ordersLabel = String(totalOrders);
  const positionsLabel = String(openPositions);
  const avgFillTime = averageFillTimeMs != null ? `${averageFillTimeMs} ms` : '--';
  const executionHealthLabel = executionHealth != null ? `${executionHealth}` : '--';
  const executionHealthColorClass = executionHealth != null && executionHealth >= 80
    ? styles.green
    : executionHealth != null && executionHealth >= 50
      ? styles.yellow
      : styles.red;
  const sellCountLabel = sellCount != null ? String(sellCount) : '--';

  return (
    <div className={styles.card} style={{ borderRight: '3px solid #f85149' }}>
      {/* HEADER */}
      <div className={styles['card-header']}>
        <span>EXECUTION STATUS</span>
        <span className={styles.badge}>LIVE</span>
      </div>

      {/* 4-COLUMN SUMMARY GRID */}
      <div className={styles['exec-summary']}>
        <div className={styles['exec-item']}>
          <div className={`${styles.val} ${brokerColorClass}`}>{brokerLabel}</div>
          <div style={{ fontSize: 10, color: '#8b949e' }}>BROKER</div>
        </div>
        <div className={styles['exec-item']}>
          <div className={styles.val}>{ordersLabel}</div>
          <div style={{ fontSize: 10, color: '#8b949e' }}>ORDERS</div>
        </div>
        <div className={styles['exec-item']}>
          <div className={styles.val}>{positionsLabel}</div>
          <div style={{ fontSize: 10, color: '#8b949e' }}>POSITIONS</div>
        </div>
        <div className={styles['exec-item']}>
          <div className={`${styles.val} ${executionHealthColorClass}`}>{executionHealthLabel}</div>
          <div style={{ fontSize: 10, color: '#8b949e' }}>EXECUTION HEALTH</div>
        </div>
      </div>

      {/* ORDER DETAILS TABLE */}
      <table className={styles['exec-table']}>
        <thead>
          <tr>
            <th>ORDERS</th>
            <th>TODAY</th>
            <th>SELL</th>
            <th>REJECTED</th>
            <th>PENDING</th>
            <th>Avg. FILL TIME</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>{String(totalOrders)}</td>
            <td>{String(todayOrders)}</td>
            <td>{sellCountLabel}</td>
            <td>{String(rejectedOrders)}</td>
            <td className={styles.pending}>{String(pendingOrders)}</td>
            <td>{avgFillTime}</td>
          </tr>
        </tbody>
      </table>
    </div>
  );
};

export default React.memo(ExecutionStatus);

