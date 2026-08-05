/**
 * ===============================================================
 * LatencyBadge — Colored latency indicator
 * Layer 0 — Shared Infrastructure
 * ===============================================================
 *
 * Displays server→client latency with color coding:
 *   < 30ms   → green (fast)
 *   < 100ms  → amber (moderate)
 *   >= 100ms → red (slow)
 *
 * ===============================================================
 */

import React from "react";

export interface LatencyBadgeProps {
  /** Latency in milliseconds. */
  latency: number;
}

function latencyColor(ms: number): string {
  if (ms < 30) return "#22C55E";
  if (ms < 100) return "#F59E0B";
  return "#EF4444";
}

const LatencyBadge: React.FC<LatencyBadgeProps> = ({ latency }) => {
  const color = latencyColor(latency);

  return (
    <span
      style={{
        color,
        fontSize: 9,
        fontWeight: 900,
        fontFamily: "'JetBrains Mono', Consolas, monospace",
        whiteSpace: "nowrap",
      }}
    >
      {latency < 1000 ? `${latency}ms` : `${(latency / 1000).toFixed(1)}s`}
    </span>
  );
};

export default React.memo(LatencyBadge);
