/**
 * ===============================================================
 * LastUpdated — Displays time since last data update
 * Layer 0 — Shared Infrastructure
 * ===============================================================
 *
 * Shows a human-readable "X ago" label based on the timestamp.
 * Updates automatically every second via internal timer.
 *
 * ===============================================================
 */

import React, { useEffect, useState } from "react";

export interface LastUpdatedProps {
  /** Timestamp of last update (epoch ms). */
  timestamp: number;
}

function formatAge(now: number, ts: number): string {
  const age = now - ts;
  if (age < 1000) return "now";
  if (age < 60000) return `${Math.floor(age / 1000)}s ago`;
  const mins = Math.floor(age / 60000);
  const secs = Math.floor((age % 60000) / 1000);
  return `${mins}m ${secs}s ago`;
}

const LastUpdated: React.FC<LastUpdatedProps> = ({ timestamp }) => {
  const [now, setNow] = useState(Date.now);

  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(id);
  }, []);

  return (
    <span
      style={{
        color: "#64748B",
        fontSize: 8,
        fontWeight: 700,
        fontFamily: "'JetBrains Mono', Consolas, monospace",
        whiteSpace: "nowrap",
      }}
    >
      {formatAge(now, timestamp)}
    </span>
  );
};

export default React.memo(LastUpdated);
