/**
 * ===============================================================
 * ConnectionBadge — LIVE / STALE / OFFLINE status badge
 * Layer 0 — Shared Infrastructure
 * ===============================================================
 *
 * Displays a colored badge reflecting the data pipeline connection.
 *
 * States:
 *   connected    → "LIVE" (green)
 *   stale        → "STALE" (amber)
 *   disconnected → "OFFLINE" (red)
 *   reconnecting → "RECONNECT" (amber, pulsing)
 *   unavailable  → "UNAVAIL" (red)
 *
 * ===============================================================
 */

import React from "react";
import type { ConnectionState } from "../../types/widget-state";

export interface ConnectionBadgeProps {
  state: ConnectionState;
}

function badgeConfig(state: ConnectionState): { label: string; color: string; bg: string; border: string } {
  switch (state) {
    case "connected":
      return {
        label: "LIVE",
        color: "#22C55E",
        bg: "#22C55E20",
        border: "1px solid #22C55E44",
      };
    case "reconnecting":
      return {
        label: "RECONNECT",
        color: "#F59E0B",
        bg: "#F59E0B20",
        border: "1px solid #F59E0B44",
      };
    case "disconnected":
    case "unavailable":
      return {
        label: "OFFLINE",
        color: "#EF4444",
        bg: "#EF444420",
        border: "1px solid #EF444444",
      };
    default:
      return {
        label: "UNKNOWN",
        color: "#94A3B8",
        bg: "#94A3B820",
        border: "1px solid #94A3B844",
      };
  }
}

const ConnectionBadge: React.FC<ConnectionBadgeProps> = ({ state }) => {
  const cfg = badgeConfig(state);

  return (
    <div
      style={{
        background: cfg.bg,
        color: cfg.color,
        border: cfg.border,
        borderRadius: 999,
        padding: "2px 8px",
        fontSize: 9,
        fontWeight: 900,
        textTransform: "uppercase",
        letterSpacing: "0.12em",
        lineHeight: 1.4,
        whiteSpace: "nowrap",
      }}
    >
      {cfg.label}
    </div>
  );
};

export default React.memo(ConnectionBadge);
