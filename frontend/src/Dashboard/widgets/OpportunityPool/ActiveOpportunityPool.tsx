import React, { useState } from "react";
import { useOpportunityList, useOpportunitySummary } from "./useOpportunitySummary";
import { WidgetState } from "../shared/WidgetState";
import { formatCount, formatCurrency } from "../shared/format";
import type { Opportunity } from "./types";

/**
 * ActiveOpportunityPool — unified view of all AI-identified opportunities
 * competing for capital allocation. Backend-driven via GET /api/v1/opportunities
 * and GET /api/v1/opportunities/summary. No mock data.
 */
export function ActiveOpportunityPool() {
  const { data: opportunities, isLoading, error } = useOpportunityList();
  const summary = useOpportunitySummary();

  const [selectedRow, setSelectedRow] = useState<Opportunity | null>(null);
  const [activeTab, setActiveTab] = useState<
    "OVERVIEW" | "ANALYSIS" | "RISK" | "CAPITAL" | "HISTORY"
  >("OVERVIEW");

  const list = Array.isArray(opportunities) ? opportunities : [];
  const selected = selectedRow ?? list[0] ?? null;

  const scoreColor = (score: number | null | undefined) => {
    if (score == null) return "#64748b";
    if (score >= 90) return "#4ade80";
    if (score >= 80) return "#a3e635";
    if (score >= 70) return "#fbbf24";
    return "#f87171";
  };

  const kpis = [
    {
      label: "TOTAL OPPORTUNITIES",
      value: formatCount(summary?.data?.totalOpportunities),
      sub: "In Pool",
      color: "#60a5fa",
    },
    {
      label: "TRADABLE",
      value: formatCount(summary?.data?.tradable),
      sub: "Risk Approved",
      color: "#4ade80",
    },
    {
      label: "WATCHLIST",
      value: formatCount(summary?.data?.watchlist),
      sub: "High Quality",
      color: "#c084fc",
    },
    {
      label: "AVG CONFIDENCE",
      value:
        summary?.data?.averageConfidence != null
          ? `${summary.data.averageConfidence}%`
          : "N/A",
      sub: "Across Pool",
      color: "#fbbf24",
    },
    {
      label: "AVG EV",
      value:
        summary?.data?.averageEV != null
          ? `${summary.data.averageEV}R`
          : "N/A",
      sub: "Expected Value",
      color: "#22d3ee",
    },
    {
      label: "MARKET BIAS",
      value: summary?.data?.marketBias ?? "N/A",
      sub: "Trending Regime",
      color: "#4ade80",
    },
  ];

  const directionClass = (d: string | null | undefined) =>
    d === "SELL" ? "text-[#f87171]" : "text-[#4ade80]";

  const actionClass = (a: string | null | undefined) =>
    a === "SELL" ? "text-[#f87171]" : "text-[#4ade80]";

  return (
    <div className="section-card overflow-hidden">
      {/* Section Header */}
      <div className="flex items-center justify-between px-5 py-3 border-b border-border">
        <div className="flex items-center gap-3">
          <span className="text-sm font-700 text-foreground tracking-wide uppercase">
            Active Opportunity Pool
          </span>
          <span className="bg-[#1e293b] text-[#60a5fa] text-xs font-bold px-2 py-0.5 rounded">
            {formatCount(summary?.data?.totalOpportunities)}
          </span>
          <span className="text-xs text-[#64748b] hidden md:block">
            Unified view of all AI-identified opportunities competing for capital allocation
          </span>
        </div>
      </div>

      {/* KPI Cards Row */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 border-b border-border">
        {kpis.map((kpi, i) => (
          <div
            key={i}
            className="flex items-center gap-2 px-4 py-3 border-r border-border last:border-r-0"
          >
            <div>
              <div className="text-[10px] text-[#64748b] uppercase tracking-wider font-600">
                {kpi.label}
              </div>
              <div className="text-xl font-800 leading-tight" style={{ color: kpi.color }}>
                {kpi.value}
              </div>
              <div className="text-[10px] text-[#64748b]">{kpi.sub}</div>
            </div>
          </div>
        ))}
      </div>

      {/* Table */}
      <div className="flex divide-x divide-border">
        <div className="flex-1 overflow-x-auto min-w-0">
          <WidgetState
            loading={isLoading}
            error={error}
            hasData={list.length > 0}
          >
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b border-border bg-[#080c14]">
                  {[
                    "RANK",
                    "SYMBOL",
                    "DIRECTION",
                    "STRATEGY",
                    "PROB.",
                    "EV (₹)",
                    "CONFIDENCE",
                    "RISK",
                    "ACTION",
                  ].map((col) => (
                    <th
                      key={col}
                      className="px-3 py-2.5 text-left text-[10px] font-600 text-[#64748b] uppercase tracking-wider whitespace-nowrap"
                    >
                      {col}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {list.map((opp) => {
                  const isSelected = selected?.rank === opp.rank;
                  return (
                    <tr
                      key={opp.id ?? opp.rank}
                      onClick={() => setSelectedRow(opp)}
                      className={`border-b border-border cursor-pointer transition-colors ${
                        isSelected ? "bg-[#0f1e2e]" : "hover:bg-[#0a1020]"
                      }`}
                    >
                      <td className="px-3 py-2.5">
                        <span className="w-6 h-6 inline-flex items-center justify-center bg-[#1e293b] rounded text-[11px] font-700 text-[#94a3b8]">
                          {opp.rank}
                        </span>
                      </td>
                      <td className="px-3 py-2.5">
                        <div className="font-700 text-[#e2e8f0] text-[11px] leading-tight">
                          {opp.symbol}
                        </div>
                        {opp.instrument && (
                          <div className="text-[9px] text-[#64748b]">{opp.instrument}</div>
                        )}
                      </td>
                      <td className="px-3 py-2.5">
                        <span className={`font-700 text-[11px] ${directionClass(opp.direction)}`}>
                          {opp.direction ?? "N/A"}
                        </span>
                      </td>
                      <td className="px-3 py-2.5">
                        <div className="font-600 text-[#e2e8f0] text-[11px]">
                          {opp.strategy ?? "N/A"}
                        </div>
                      </td>
                      <td className="px-3 py-2.5">
                        <div className="font-700 text-[#e2e8f0] text-[11px]">
                          {opp.probability ?? "N/A"}
                          {opp.probability != null ? "%" : ""}
                        </div>
                      </td>
                      <td className="px-3 py-2.5 font-600 text-[#e2e8f0] text-[11px]">
                        {opp.expectedValue != null ? formatCurrency(opp.expectedValue) : "N/A"}
                      </td>
                      <td className="px-3 py-2.5">
                        <div className="flex items-center gap-2">
                          <div className="w-16 h-1 bg-[#1e293b] rounded-full overflow-hidden">
                            <div
                              className="h-full rounded-full bg-[#4ade80]"
                              style={{ width: `${opp.confidence ?? 0}%` }}
                            />
                          </div>
                          <span className="text-[10px] text-[#94a3b8]">
                            {opp.confidence ?? "N/A"}
                          </span>
                        </div>
                      </td>
                      <td className="px-3 py-2.5">
                        <span className="font-700 text-[10px] text-[#fbbf24]">
                          {opp.risk ?? "N/A"}
                        </span>
                      </td>
                      <td className="px-3 py-2.5">
                        <span className={`font-700 text-[10px] ${actionClass(opp.action)}`}>
                          {opp.action ?? "N/A"}
                        </span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </WidgetState>
        </div>

        {/* Right Detail Panel */}
        {selected && (
          <div className="w-[320px] xl:w-[360px] flex-shrink-0 flex flex-col bg-[#080c14]">
            <div className="px-4 py-3 border-b border-border">
              <div className="font-800 text-[#e2e8f0] text-sm leading-tight">
                {selected.symbol}
              </div>
              <div className="text-[10px] text-[#64748b]">
                {selected.instrument ?? "—"} · Rank {selected.rank}
              </div>
            </div>

            <div className="flex border-b border-border px-4">
              {(["OVERVIEW", "RISK", "CAPITAL"] as const).map((tab) => (
                <button
                  key={tab}
                  onClick={() => setActiveTab(tab)}
                  className={`text-[10px] font-600 px-3 py-2.5 border-b-2 transition-colors ${
                    activeTab === tab
                      ? "border-[#60a5fa] text-[#60a5fa]"
                      : "border-transparent text-[#64748b] hover:text-[#94a3b8]"
                  }`}
                >
                  {tab}
                </button>
              ))}
            </div>

            <div className="flex-1 overflow-y-auto p-4 space-y-3">
              {activeTab === "OVERVIEW" && (
                <>
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] font-700 text-[#94a3b8] uppercase">
                      Brain Score
                    </span>
                    <span
                      className="font-800 text-sm"
                      style={{ color: scoreColor(selected.brainScore) }}
                    >
                      {selected.brainScore ?? "N/A"}
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] text-[#64748b]">Entry</span>
                    <span className="text-[10px] font-600 text-[#e2e8f0]">
                      {selected.entry != null ? formatCurrency(selected.entry) : "N/A"}
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] text-[#64748b]">Stop Loss</span>
                    <span className="text-[10px] font-600 text-[#f87171]">
                      {selected.stopLoss != null ? formatCurrency(selected.stopLoss) : "N/A"}
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] text-[#64748b]">Target 1</span>
                    <span className="text-[10px] font-600 text-[#4ade80]">
                      {selected.target1 != null ? formatCurrency(selected.target1) : "N/A"}
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] text-[#64748b]">Target 2</span>
                    <span className="text-[10px] font-600 text-[#4ade80]">
                      {selected.target2 != null ? formatCurrency(selected.target2) : "N/A"}
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] text-[#64748b]">Reward : Risk</span>
                    <span className="text-[10px] font-600 text-[#e2e8f0]">
                      {selected.rewardRisk != null ? `${selected.rewardRisk}R` : "N/A"}
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] text-[#64748b]">Liquidity</span>
                    <span className="text-[10px] font-600 text-[#e2e8f0]">
                      {selected.liquidity != null ? formatCount(selected.liquidity) : "N/A"}
                    </span>
                  </div>
                </>
              )}

              {activeTab === "RISK" && (
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] text-[#64748b]">Risk Level</span>
                    <span className="text-[10px] font-700 text-[#fbbf24]">
                      {selected.risk ?? "N/A"}
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] text-[#64748b]">Badge</span>
                    <span className="text-[10px] font-600 text-[#e2e8f0]">
                      {selected.badge ?? "N/A"}
                    </span>
                  </div>
                </div>
              )}

              {activeTab === "CAPITAL" && (
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] text-[#64748b]">Current Price</span>
                    <span className="text-[10px] font-600 text-[#e2e8f0]">
                      {selected.currentPrice != null
                        ? formatCurrency(selected.currentPrice)
                        : "N/A"}
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] text-[#64748b]">Expiry</span>
                    <span className="text-[10px] font-600 text-[#e2e8f0]">
                      {selected.expiry ?? "N/A"}
                    </span>
                  </div>
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default ActiveOpportunityPool;
