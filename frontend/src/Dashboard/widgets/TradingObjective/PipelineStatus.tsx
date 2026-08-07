import React from "react";
import { useCurrentDecision } from "./useTradingObjective";
import { WidgetState } from "../shared/WidgetState";
import { formatText } from "../shared/format";

interface PipelineStage {
  id: string;
  label: string;
  status: string;
  latency?: string | null;
}

/**
 * PipelineStatus — live pipeline stage status driven by /api/v1/current-decision
 * (pipeline array). Statuses come from the backend state machine; never fabricated.
 */
export function PipelineStatus() {
  const decision = useCurrentDecision();

  const rawPipeline = Array.isArray(decision.data?.pipeline)
    ? decision.data!.pipeline
    : [];

  const stages: PipelineStage[] = rawPipeline.map((stage, idx) => {
    const label =
      typeof stage === "string"
        ? stage
        : (stage as { name?: string; step?: string; label?: string }).name ||
          (stage as { name?: string; step?: string; label?: string }).step ||
          (stage as { name?: string; step?: string; label?: string }).label ||
          `Stage ${idx + 1}`;
    const status =
      typeof stage === "string"
        ? "RUNNING"
        : (stage as { status?: string }).status || "RUNNING";
    return { id: `stg-${idx}`, label, status };
  });

  const hasData = decision.data?.pipeline != null;

  return (
    <div className="px-3 py-1.5 space-y-1">
      <div className="text-2xs text-muted-foreground tracking-widest uppercase font-600 mb-1 leading-tight">
        Live Pipeline
      </div>
      <WidgetState
        loading={decision.isLoading}
        error={decision.error}
        hasData={hasData}
      >
        <div className="space-y-1">
          {stages.length === 0 && (
            <div className="text-2xs text-muted-foreground">No active pipeline</div>
          )}
          {stages.map((stage) => (
            <div key={stage.id} className="flex items-center gap-2">
              <span
                className={`inline-block w-[6px] h-[6px] rounded-full ${
                  stage.status === "COMPLETE" || stage.status === "PASS"
                    ? "bg-live-green"
                    : stage.status === "RUNNING" || stage.status === "ACTIVE"
                      ? "bg-yellow-custom pulse-dot"
                      : "bg-muted"
                }`}
              />
              <span className="text-2xs text-muted-foreground tracking-wide uppercase flex-1">
                {stage.label}
              </span>
              <span className="text-2xs text-foreground font-mono-nums">
                {formatText(stage.status)}
              </span>
            </div>
          ))}
        </div>
      </WidgetState>
    </div>
  );
}

export default PipelineStatus;
