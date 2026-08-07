import React from "react";
import SessionClock from "../../app/components/SessionClock";
import { useDashboardHeader } from "../CapitalStatus/useCapitalStatus";
import { WidgetState } from "../shared/WidgetState";
import { formatText } from "../shared/format";

/**
 * SessionInfoPanel — market session status driven by GET /api/v1/dashboard/header.
 * Market OPEN/CLOSED comes from the backend's market_status_service.
 */
export function SessionInfoPanel() {
  const { data, isLoading, error } = useDashboardHeader();

  const marketStatus = data?.marketStatus ?? null;
  const feedStatus = data?.feedStatus ?? null;
  const dataSource = data?.dataSource ?? null;

  const rows = [
    {
      id: "sess-status",
      label: "MARKET STATUS",
      value: formatText(marketStatus),
      valueClass:
        marketStatus === "LIVE" || marketStatus === "OPEN"
          ? "text-live-green font-700"
          : "text-warning font-700",
    },
    {
      id: "sess-feed",
      label: "FEED STATUS",
      value: formatText(feedStatus),
      valueClass: "text-warning font-700",
    },
    {
      id: "sess-source",
      label: "DATA SOURCE",
      value: formatText(dataSource),
      valueClass: "text-foreground font-700",
    },
  ];

  return (
    <div className="section-card p-3 flex flex-col gap-2">
      <div className="flex items-center gap-2">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="var(--warning)" strokeWidth="1.8">
          <circle cx="12" cy="12" r="10" />
          <polyline points="12,6 12,12 16,14" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
        <span className="text-xs font-700 text-foreground tracking-wide uppercase">
          Session Info
        </span>
      </div>

      <WidgetState loading={isLoading} error={error} hasData={!!data}>
        <div className="space-y-1.5">
          {rows.map((row) => (
            <div key={row.id} className="flex items-center justify-between">
              <span className="text-2xs text-muted-foreground tracking-wide uppercase font-500">
                {row.label}
              </span>
              <span className={`text-xs font-mono-nums ${row.valueClass}`}>{row.value}</span>
            </div>
          ))}
        </div>
        <SessionClock />
      </WidgetState>
    </div>
  );
}

export default SessionInfoPanel;
