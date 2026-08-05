/**
 * DashboardPage — Mounts the isolated `frontend/src/Dashboard` UI module
 * into the Vite + React app.
 *
 * Assembly order (UI Refinement — Bloomberg-style compact terminal):
 *   1. Top Summary Cards (KpiCardsRow) — full width, compact
 *   2. Romala's Live AI Trading Hero — ONE bordered container wrapping:
 *        TradingObjectiveSection (Trading Context | Pipeline | Key Objectives),
 *        StatsRow (7 stat cards), BottomPanels (Capital Status | AI Insights |
 *        Runtime Health | Session Info)
 *   3. Active Opportunity Pool
 *   4. Bottom status bar — provided by AppShell's pinned footer
 *
 * The hero uses a single production header (from TradingObjectiveSection) —
 * no duplicate outer header. All hero content fits within one viewport.
 */

import { memo } from 'react';
import KpiCardsRow from '../../Dashboard/app/components/KpiCardsRow';
import TradingObjectiveSection from '../../Dashboard/app/components/TradingObjectiveSection';
import StatsRow from '../../Dashboard/app/components/StatsRow';
import BottomPanels from '../../Dashboard/app/components/BottomStatusBar';
import ActiveOpportunityPool from '../../Dashboard/app/components/ActiveOpportunityPool';

// Isolated Dashboard styles (imported only here)
import '../../Dashboard/styles/dashboard.css';

/**
 * HeroBody — the inner sections of the "Romala's Live AI Trading" hero.
 * Memoized: these are static/static-data components and should not
 * re-render unless the parent changes.
 */
const HeroBody = memo(function HeroBody() {
  return (
    <div className="dashboard-hero-body">
      <TradingObjectiveSection />
      <StatsRow />
      <BottomPanels />
    </div>
  );
});

function DashboardPage() {
  return (
    <div className="dashboard-page-root">
      <div className="dashboard-inner">
        {/* 1. Top KPI Row — full width, compact */}
        <KpiCardsRow />

        {/* 2. Romala's Live AI Trading — one large bordered hero container.
            Single title lives in TradingObjectiveSection (no duplicate header). */}
        <section className="dashboard-hero" aria-label="Romala's Live AI Trading">
          <HeroBody />
        </section>

        {/* 3. Active Opportunity Pool */}
        <ActiveOpportunityPool />
      </div>
    </div>
  );
}

export default DashboardPage;
