import React from 'react';
import KpiCardsRow from '@/app/components/KpiCardsRow';
import TradingObjectiveSection from '@/app/components/TradingObjectiveSection';
import StatsRow from '@/app/components/StatsRow';
import BottomPanels from '@/app/components/BottomPanels';
import ActiveOpportunityPool from '@/app/components/ActiveOpportunityPool';
import AppNav from '@/components/AppNav';

export default function LiveAITradingDashboard() {
  return (
    <div className="min-h-screen bg-background text-foreground">
      <AppNav />
      <main className="w-full max-w-screen-2xl mx-auto px-4 lg:px-6 xl:px-8 2xl:px-10 py-4 space-y-4">
        {/* 1. Top KPI Row */}
        <KpiCardsRow />

        {/* 2. Live AI Trading Objective Section */}
        <TradingObjectiveSection />

        {/* 3. Stats Row with Sparklines */}
        <StatsRow />

        {/* 4. Bottom 4 Panels */}
        <BottomPanels />

        {/* 5. Active Opportunity Pool */}
        <ActiveOpportunityPool />
      </main>
    </div>
  );
}