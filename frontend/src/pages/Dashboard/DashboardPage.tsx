/**
 * DashboardPage — Mounts the Bloomberg-style terminal Dashboard UI
 * (look & layout from new-ui.md) while keeping all values wired to the
 * existing backend widget hooks (Zerodha live data). No mock/hardcoded data.
 *
 * Layout (3 rows):
 *   1. KpiCardsRow — top KPI strip (backend opportunity summary)
 *   2. TradingObjectiveSection — "LIVE AI TRADING OBJECTIVE" hero
 *      (context | pipeline | objectives → stats → capital | insights |
 *       health | session)
 *   3. ActiveOpportunityPool — opportunities table + details drawer
 *
 * All data flows through DashboardDataProvider → useDashboard(), which
 * aggregates the existing backend widget hooks. No backend changes.
 */
import { memo } from 'react';
import { DashboardDataProvider } from '../../Dashboard/providers/DashboardDataProvider';
import { KpiCardsRow } from '../../Dashboard/components/KpiCardsRow';
import { TradingObjectiveSection } from '../../Dashboard/components/TradingObjectiveSection';
import { ActiveOpportunityPool } from '../../Dashboard/components/ActiveOpportunityPool';

// Isolated Dashboard styles (Bloomberg-style, scoped under .dashboard-page-root)
import '../../Dashboard/styles/dashboard.css';

/**
 * HeroRows — the hero section "LIVE AI TRADING OBJECTIVE".
 * Memoized: re-renders only when the provider data changes.
 */
const HeroRows = memo(function HeroRows() {
  return <TradingObjectiveSection />;
});

function DashboardPage() {
  return (
    <DashboardDataProvider>
      <div className="dashboard-page-root">
        <div className="dashboard-inner">
          {/* 1. Top KPI Row — full width, compact (backend summary) */}
          <KpiCardsRow />

          {/* 2. Romala's Live AI Trading — one large bordered hero container */}
          <HeroRows />

          {/* 3. Active Opportunity Pool */}
          <ActiveOpportunityPool />
        </div>
      </div>
    </DashboardDataProvider>
  );
}

export default DashboardPage;
