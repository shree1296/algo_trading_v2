import React from "react";
import { useOpportunitySummary } from "../OpportunityPool/useOpportunitySummary";
import { WidgetState } from "../shared/WidgetState";
import type { TopReasoningItem } from "../OpportunityPool/types";

/**
 * AiInsightsPanel — "Top AI Reasoning" (Section 3C).
 *
 * Backend-owned (DecisionTrace / ExpectedValueResult / RiskEngine / Liquidity
 * Engine / Brain Engine). The backend sends the FINAL ORDERED list (max 5) of
 * `{ text, polarity }`. The frontend NEVER assembles reasons, never sorts, and
 * never derives polarity — it renders exactly what the backend returns.
 *
 * Polarity is only used to pick the icon (✔ positive / ⚠ warning). When the
 * backend returns an empty list (or none), the panel renders N/A.
 */
export function AiInsightsPanel() {
  const { data, isLoading, error } = useOpportunitySummary();

  const reasons: TopReasoningItem[] = Array.isArray(data?.topReasoning)
    ? data!.topReasoning.slice(0, 5)
    : [];

  return (
    <div className="section-card p-3 flex flex-col gap-2">
      <div className="flex items-center gap-2">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="var(--purple)" strokeWidth="1.8">
          <path d="M9.5 2A2.5 2.5 0 0 1 12 4.5v15a2.5 2.5 0 0 1-4.96-.46 2.5 2.5 0 0 1-2.96-3.08 3 3 0 0 1-.34-5.58 2.5 2.5 0 0 1 1.32-4.24 2.5 2.5 0 0 1 4.44-1.14Z" />
          <path d="M14.5 2A2.5 2.5 0 0 0 12 4.5v15a2.5 2.5 0 0 0 4.96-.46 2.5 2.5 0 0 0 2.96-3.08 3 3 0 0 0 .34-5.58 2.5 2.5 0 0 0-1.32-4.24 2.5 2.5 0 0 0-4.44-1.14Z" />
        </svg>
        <span className="text-xs font-700 text-foreground tracking-wide uppercase">
          Top AI Reasoning
        </span>
        <div className="live-badge ml-auto">
          <span className="pulse-dot inline-block w-[5px] h-[5px] rounded-full bg-live-green" />
          LIVE
        </div>
      </div>

      <WidgetState loading={isLoading} error={error} hasData={reasons.length > 0}>
        <div className="space-y-1.5">
          {reasons.map((reason, idx) => {
            const isPositive = reason.polarity !== "warning";
            return (
              <div
                key={`reason-${idx}`}
                className="flex items-start gap-2"
                data-testid={isPositive ? "reason-positive" : "reason-warning"}
              >
                <span
                  className={`flex-shrink-0 mt-0.5 text-xs font-700 leading-none ${
                    isPositive ? "text-live-green" : "text-amber-400"
                  }`}
                >
                  {isPositive ? "✔" : "⚠"}
                </span>
                <span className="text-xs text-foreground leading-snug">{reason.text}</span>
              </div>
            );
          })}
        </div>
      </WidgetState>
    </div>
  );
}

export default AiInsightsPanel;
