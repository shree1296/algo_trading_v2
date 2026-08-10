import React from "react";
import MiniSparkline from "../../app/components/MiniSparkline";
import { useScannerStatus, useScannerCandidates } from "./useScannerStatus";
import { useOpportunitySummary } from "../OpportunityPool/useOpportunitySummary";
import { WidgetState } from "../shared/WidgetState";
import { formatCount } from "../shared/format";

const NA = "N/A";

const colorMap = {
  teal: "#00d4aa",
  purple: "#8b5cf6",
  orange: "#f97316",
} as const;

type StatCard = {
  id: string;
  label: string;
  sublabel: string;
  value: string;
  color: keyof typeof colorMap;
  sparkData: number[];
};

/**
 * StatsRow — real-time pipeline stats driven by scanner status + opportunity summary.
 * All values come from the backend; no fabricated sparklines (N/A when absent).
 */
export function StatsRow() {
  const scanner = useScannerStatus();
  const candidates = useScannerCandidates();
  const summary = useOpportunitySummary();

  // Sparkline data is only meaningful if the backend provides it. Scanner
  // candidates count is used as a real signal. No mock series.
  const candidateCount = Array.isArray(candidates.data?.candidates)
    ? candidates.data!.candidates.length
    : null;
  const scannedCount = scanner.data?.scannedCount ?? null;
  const predictionCount = scanner.data?.predictionCount ?? null;
  const totalOpp = summary.data?.totalOpportunities ?? null;
  const tradable = summary.data?.tradable ?? null;

  // Decision Trace — backend-owned (DecisionTrace Engine). trackedCount and
  // coveragePercent are produced by the backend. The frontend NEVER computes
  // coveragePercent; it renders exactly what the backend returns (or N/A when
  // the value is absent).
  const decisionTraceBlock = summary.data?.statistics?.decisionTrace ?? null;
  const decisionTraceCount = decisionTraceBlock?.trackedCount ?? null;
  const coveragePercent = decisionTraceBlock?.coveragePercent ?? null;
  const decisionTraceSublabel =
    coveragePercent != null ? `${coveragePercent}% Tracked` : NA;

  const stats: StatCard[] = [
    {
      id: "stat-scanned",
      label: "SYMBOLS SCANNED",
      sublabel: "(30M)",
      value: formatCount(scannedCount),
      color: "teal",
      sparkData: [],
    },
    {
      id: "stat-candidates",
      label: "CANDIDATES FOUND",
      sublabel: "(30M)",
      value: formatCount(candidateCount),
      color: "purple",
      sparkData: [],
    },
    {
      id: "stat-evaluated",
      label: "DECISION TRACE",
      sublabel: decisionTraceSublabel,
      value: formatCount(decisionTraceCount),
      color: "purple",
      sparkData: [],
    },
    {
      id: "stat-pool",
      label: "OPPORTUNITIES IN POOL",
      sublabel: "",
      value: formatCount(totalOpp),
      color: "orange",
      sparkData: [],
    },
    {
      id: "stat-tradable",
      label: "TRADABLE",
      sublabel: "(OPPORTUNITIES)",
      value: formatCount(tradable),
      color: "teal",
      sparkData: [],
    },
    {
      id: "stat-orders",
      label: "ORDERS PENDING",
      sublabel: "",
      value: "N/A",
      color: "orange",
      sparkData: [],
    },
    {
      id: "stat-positions",
      label: "OPEN POSITIONS",
      sublabel: "",
      value: "N/A",
      color: "purple",
      sparkData: [],
    },
  ];

  const hasData =
    scannedCount != null ||
    candidateCount != null ||
    predictionCount != null ||
    totalOpp != null ||
    tradable != null;

  return (
    <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-7 gap-2">
      <WidgetState
        loading={scanner.isLoading && summary.isLoading}
        error={scanner.error || summary.error}
        hasData={hasData}
      >
        {stats.map((stat) => (
          <div key={stat.id} className="stat-mini-card flex flex-col gap-0.5">
            <div className="flex flex-col gap-0">
              <span className="text-2xs text-muted-foreground tracking-widest uppercase font-600 leading-tight">
                {stat.label}
              </span>
              {stat.sublabel && (
                <span className="text-2xs text-muted-foreground leading-tight">{stat.sublabel}</span>
              )}
            </div>
            <div className="flex items-end justify-between mt-0.5 gap-2">
              <span className="font-mono-nums font-700 text-lg text-foreground">
                {stat.value}
              </span>
              {stat.sparkData.length > 0 && (
                <div className="flex-shrink-0 w-[52px] h-[20px]">
                  <MiniSparkline data={stat.sparkData} color={colorMap[stat.color]} />
                </div>
              )}
            </div>
          </div>
        ))}
      </WidgetState>
    </div>
  );
}

export default StatsRow;
