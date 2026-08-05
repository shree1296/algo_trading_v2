/app/frontend/src/pages/Dashboard/Dashboard.jsx



import React, { useState } from "react";
import { useDashboard } from "@/hooks/useDashboard";
import TopSummaryCards from "./components/TopSummaryCards";
import LiveTradingObjective from "./components/LiveTradingObjective";
import StatSparklines from "./components/StatSparklines";
import CapitalStatus from "./components/CapitalStatus";
import AIInsights from "./components/AIInsights";
import RuntimeHealth from "./components/RuntimeHealth";
import SessionInfo from "./components/SessionInfo";
import OpportunityPool from "./components/OpportunityPool";
import BottomStatusBar from "./components/BottomStatusBar";
import { DASH } from "@/constants/testIds";

export default function Dashboard() {
  const { data, isLoading, isError } = useDashboard();
  const [selectedOpp, setSelectedOpp] = useState(null);

  return (
    <div className="min-h-screen w-full" data-testid={DASH.root}>
      <main className="px-4 md:px-6 pt-5 pb-4 space-y-3 max-w-[1600px] mx-auto">
        {isError && (
          <div className="panel p-4 text-sm t-pink border-red-500/40" data-testid="dashboard-error">
            Failed to reach backend. Retrying...
          </div>
        )}

        <TopSummaryCards cards={data?.summary_cards} loading={isLoading} />

        <LiveTradingObjective objective={data?.objective} pipeline={data?.pipeline} />

        <StatSparklines stats={data?.stats} />

        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-3">
          <CapitalStatus capital={data?.capital} />
          <AIInsights insights={data?.insights} />
          <RuntimeHealth health={data?.health} />
          <SessionInfo session={data?.session} />
        </div>

        <OpportunityPool
          poolStats={data?.pool_stats}
          selectedId={selectedOpp}
          onSelect={setSelectedOpp}
          onClose={() => setSelectedOpp(null)}
        />
      </main>

      <BottomStatusBar runtime={data?.runtime} health={data?.health} />
    </div>
  );
}

---------------------------------------------------------------------------------------------------