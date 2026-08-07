import React from "react";
import KpiCard from "../../app/components/KpiCard";
import { useOpportunitySummary } from "./useOpportunitySummary";
import { WidgetState } from "../shared/WidgetState";
import { formatCount, formatPercent, formatText } from "../shared/format";

/**
 * KpiCardsRow — top KPI strip driven by GET /api/v1/opportunities/summary.
 * Pure presentation: values come straight from the backend summary.
 */
export function KpiCardsRow() {
  const { data, isLoading, error } = useOpportunitySummary();

  const kpiDefinitions = [
    {
      id: "kpi-total-opp",
      label: "TOTAL OPPORTUNITIES",
      value: formatCount(data?.totalOpportunities),
      sub: "Active in Pool",
      iconType: "grid" as const,
      color: "teal" as const,
    },
    {
      id: "kpi-tradable",
      label: "TRADABLE",
      value: formatCount(data?.tradable),
      sub: "Ready for Allocation",
      iconType: "target" as const,
      color: "teal" as const,
    },
    {
      id: "kpi-watchlist",
      label: "WATCHLIST",
      value: formatCount(data?.watchlist),
      sub: "High Quality",
      iconType: "star" as const,
      color: "orange" as const,
    },
    {
      id: "kpi-confidence",
      label: "AVG CONFIDENCE",
      value: formatPercent(data?.averageConfidence),
      sub: "Across Opportunities",
      iconType: "shield" as const,
      color: "teal" as const,
      large: true,
    },
    {
      id: "kpi-ev",
      label: "AVG EV",
      value: data?.averageEV != null ? `${data.averageEV}R` : "N/A",
      sub: "Expected Value",
      iconType: "chart" as const,
      color: "purple" as const,
    },
    {
      id: "kpi-bias",
      label: "MARKET BIAS",
      value: formatText(data?.marketBias),
      sub: "Trending Regime",
      iconType: "trend" as const,
      color: "green" as const,
      valueLarge: true,
    },
    {
      id: "kpi-strategies",
      label: "ACTIVE STRATEGIES",
      value:
        Array.isArray(data?.activeStrategies) && data!.activeStrategies.length > 0
          ? formatCount(data!.activeStrategies.length)
          : "N/A",
      sub: "Running Now",
      iconType: "brain" as const,
      color: "purple" as const,
    },
  ];

  return (
    <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-7 gap-2">
      <WidgetState loading={isLoading} error={error} hasData={!!data}>
        {kpiDefinitions.map((kpi) => (
          <KpiCard key={kpi.id} {...kpi} />
        ))}
      </WidgetState>
    </div>
  );
}

export default KpiCardsRow;
