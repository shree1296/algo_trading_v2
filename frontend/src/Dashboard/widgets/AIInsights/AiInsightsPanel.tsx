import React from "react";
import { usePortfolioInsights } from "./useInsights";
import { WidgetState } from "../shared/WidgetState";
import { formatText } from "../shared/format";

/**
 * AiInsightsPanel — AI portfolio insights driven by GET /api/v2/portfolio/insights.
 * Pulls the recommendation + summary + bias from the backend Explainability/Learning projection.
 */
export function AiInsightsPanel() {
  const { data, isLoading, error } = usePortfolioInsights();

  // Build insight bullets from backend fields. Omit empties.
  const insights = [data?.summary, data?.recommendation, data?.bias]
    .map((t) => (t && t.trim() ? t.trim() : null))
    .filter((t): t is string => t !== null);

  return (
    <div className="section-card p-3 flex flex-col gap-2">
      <div className="flex items-center gap-2">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="var(--purple)" strokeWidth="1.8">
          <path d="M9.5 2A2.5 2.5 0 0 1 12 4.5v15a2.5 2.5 0 0 1-4.96-.46 2.5 2.5 0 0 1-2.96-3.08 3 3 0 0 1-.34-5.58 2.5 2.5 0 0 1 1.32-4.24 2.5 2.5 0 0 1 4.44-1.14Z" />
          <path d="M14.5 2A2.5 2.5 0 0 0 12 4.5v15a2.5 2.5 0 0 0 4.96-.46 2.5 2.5 0 0 0 2.96-3.08 3 3 0 0 0 .34-5.58 2.5 2.5 0 0 0-1.32-4.24 2.5 2.5 0 0 0-4.44-1.14Z" />
        </svg>
        <span className="text-xs font-700 text-foreground tracking-wide uppercase">
          AI Insights
        </span>
        <div className="live-badge ml-auto">
          <span className="pulse-dot inline-block w-[5px] h-[5px] rounded-full bg-live-green" />
          LIVE
        </div>
      </div>

      <WidgetState loading={isLoading} error={error} hasData={insights.length > 0}>
        <div className="space-y-1.5">
          {insights.map((ins, idx) => (
            <div key={`ins-${idx}`} className="flex items-start gap-2">
              <svg
                className="flex-shrink-0 mt-0.5"
                width="10"
                height="10"
                viewBox="0 0 12 12"
                fill="none"
              >
                <circle cx="6" cy="6" r="2" fill="var(--purple)" />
              </svg>
              <span className="text-xs text-foreground leading-snug">{ins}</span>
            </div>
          ))}
        </div>
      </WidgetState>
    </div>
  );
}

export default AiInsightsPanel;
