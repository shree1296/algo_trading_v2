import React from "react";
import { useMonitoringRuntime, usePlatformHealth } from "./useMonitoringHealth";
import { WidgetState } from "../shared/WidgetState";

type HealthItem = { id: string; label: string; latency: string };

/**
 * RealTimeHealthPanel — platform health driven by /api/v1/monitoring/health
 * and /api/v1/monitoring/runtime. Latencies and statuses come from the backend.
 */
export function RealTimeHealthPanel() {
  const runtime = useMonitoringRuntime();
  const health = usePlatformHealth();

  const latencyMs = runtime.data?.resources?.memoryUsageMb != null
    ? runtime.data!.application?.status
    : null;

  const items: HealthItem[] = [
    {
      id: "health-mdf",
      label: "Market Data Feed",
      latency:
        health.data?.feed?.status === "healthy"
          ? "HEALTHY"
          : health.data?.feed?.status === "warning"
            ? "WARNING"
            : "OFFLINE",
    },
    {
      id: "health-eb",
      label: "Event Bus",
      latency:
        health.data?.eventBus?.status === "healthy"
          ? "HEALTHY"
          : "WARNING",
    },
    {
      id: "health-ai",
      label: "AI Models",
      latency:
        health.data?.learning?.status === "healthy"
          ? "HEALTHY"
          : health.data?.learning?.status === "warning"
            ? "WARNING"
            : "OFFLINE",
    },
    {
      id: "health-broker",
      label: "Broker Connection",
      latency:
        health.data?.broker?.status === "healthy"
          ? "HEALTHY"
          : health.data?.broker?.status === "warning"
            ? "WARNING"
            : "OFFLINE",
    },
  ];

  const hasData = !!health.data && !!runtime.data;

  return (
    <div className="section-card p-3 flex flex-col gap-2">
      <div className="flex items-center gap-2">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="var(--positive)" strokeWidth="1.8">
          <polyline points="22,12 18,12 15,21 9,3 6,12 2,12" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
        <span className="text-xs font-700 text-foreground tracking-wide uppercase">
          Real-Time Health
        </span>
      </div>

      <WidgetState
        loading={health.isLoading || runtime.isLoading}
        error={health.error || runtime.error || null}
        hasData={hasData}
      >
        <div className="space-y-0">
          {items.map((item) => (
            <div key={item.id} className="health-row">
              <span className="text-xs text-foreground">{item.label}</span>
              <div className="flex items-center gap-2">
                <div className="live-badge">
                  <span className="pulse-dot inline-block w-[5px] h-[5px] rounded-full bg-live-green" />
                  {item.latency}
                </div>
              </div>
            </div>
          ))}
        </div>
      </WidgetState>
    </div>
  );
}

export default RealTimeHealthPanel;
