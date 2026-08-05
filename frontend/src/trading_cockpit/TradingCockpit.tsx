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

