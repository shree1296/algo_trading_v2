import React from "react";
import CapitalProgressBar from "../../app/components/CapitalProgressBar";
import { usePortfolioCapital } from "./useCapitalStatus";
import { WidgetState } from "../shared/WidgetState";
import { formatCurrency, formatPercent } from "../shared/format";

/**
 * CapitalStatusPanel — capital allocation driven by GET /api/v2/portfolio/capital.
 * All values come from the backend CapitalEngine projection.
 */
export function CapitalStatusPanel() {
  const { data, isLoading, error } = usePortfolioCapital();

  const available = data?.availableCapital ?? null;
  const usedMargin = data?.usedMargin ?? null;
  const reserved = data?.reservedMargin ?? null;
  const total = data?.totalCapital ?? null;

  // Risk budget used = usedMargin / totalCapital (backend-owned inputs).
  // If inputs are absent, show N/A — never fabricate.
  const riskBudgetUsed =
    usedMargin != null && total != null && total > 0
      ? (usedMargin / total) * 100
      : null;

  // Capital Efficiency — Layer 19 CapitalEngine output (backend-owned). Only
  // surfaced when calculationStatus === 'SUCCESS'. The frontend NEVER derives
  // it from allocated/available; it renders exactly this backend value.
  const calcStatus = (data?.calculationStatus ?? "").toUpperCase();
  const capitalEfficiency =
    calcStatus === "SUCCESS" && data?.capitalEfficiency != null
      ? formatPercent(data.capitalEfficiency)
      : "N/A";

  const rows = [
    {
      id: "cap-avail",
      label: "AVAILABLE CAPITAL",
      value: formatCurrency(available),
      color: "text-foreground",
    },
    {
      id: "cap-alloc",
      label: "ALLOCATED CAPITAL",
      value: formatCurrency(usedMargin),
      color: "text-foreground",
    },
    {
      id: "cap-reserved",
      label: "RESERVED CAPITAL",
      value: formatCurrency(reserved),
      color: "text-foreground",
    },
  ];

  return (
    <div className="section-card p-3 flex flex-col gap-2">
      <div className="flex items-center gap-2">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="var(--positive)" strokeWidth="1.8">
          <circle cx="12" cy="12" r="10" />
          <path d="M12 8v4l3 3" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
        <span className="text-xs font-700 text-foreground tracking-wide uppercase">
          Capital Status
        </span>
      </div>

      <WidgetState loading={isLoading} error={error} hasData={!!data}>
        <div className="space-y-1.5">
          {rows.map((row) => (
            <div key={row.id} className="flex items-center justify-between">
              <span className="text-2xs text-muted-foreground tracking-wide uppercase font-500">
                {row.label}
              </span>
              <span className={`text-xs font-700 font-mono-nums ${row.color}`}>
                {row.value}
              </span>
            </div>
          ))}
          {/* Section 3B: Capital Efficiency — Layer 19 CapitalEngine output.
              Only surfaced when calculationStatus === 'SUCCESS'. Frontend never
              derives this from allocated/available. */}
          <div className="flex items-center justify-between" data-testid="cap-efficiency">
            <span className="text-2xs text-muted-foreground tracking-wide uppercase font-500">
              CAPITAL EFFICIENCY
            </span>
            <span className="text-xs font-700 text-live-green font-mono-nums">
              {capitalEfficiency}
            </span>
          </div>
        </div>
        <div className="space-y-1 pt-1 border-t border-border">
          <div className="flex items-center justify-between">
            <span className="text-2xs text-muted-foreground tracking-wide uppercase font-500">
              RISK BUDGET USED
            </span>
            <span className="text-xs font-700 text-live-green font-mono-nums">
              {formatPercent(riskBudgetUsed)}
            </span>
          </div>
          <CapitalProgressBar
            value={riskBudgetUsed != null ? Math.min(riskBudgetUsed, 100) : 0}
          />
        </div>
      </WidgetState>
    </div>
  );
}

export default CapitalStatusPanel;
