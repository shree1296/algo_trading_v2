/**
 * =============================================================================
 * CurrentDecisionCard — Institutional-Grade Visual Redesign
 * =============================================================================
 *
 * DESIGN PHILOSOPHY
 *   Institutional terminal aesthetic (Bloomberg, Eikon, CQG).
 *   Typography-driven hierarchy — color is semantic, not decorative.
 *   2-3 second comprehension for all critical questions.
 *
 * PRESERVED INVARIANTS
 *   - All existing data fields are displayed (none removed).
 *   - No new metrics invented.
 *   - No terminology changed.
 *   - Same data types (CurrentDecisionPayload).
 *   - Same hook (useCurrentDecision).
 *   - Same container pattern (WidgetContainer + WidgetBody).
 *
 * SECTION ORDER (matches ui.md)
 *   1. Header: Title | Time | LIVE badge | Latency
 *   2. Instrument: Symbol + detail line (strike • expiry • type • layer)
 *   3. Decision: Two-column (AI SIGNAL | EXECUTION DECISION)
 *   4. Metrics: 6-column grid (Prob, Brain, Conf, Scanner, Risk, Liq)
 *   5. Pipeline: Visual workflow with stage statuses
 *   6. Rejection Details: Red-tinted banner (only when rejected)
 *   7. Diagnostics Footer: Trace | Latency | Event | Layer
 *
 * =============================================================================
 */

import React, { useMemo, useRef, useEffect, useState } from "react";
import { useCurrentDecision } from "../Hooks/useCurrentDecision";
import { useMarketStreamConnection } from "../../shared/hooks/useMarketStream";
import { WidgetContainer, WidgetBody } from "../../shared/components/widget";
import type { InstitutionalReason } from "../Types/currentDecision";

// ── Theme Tokens ─────────────────────────────────────────────────────────────
import {
  COLOR_SUCCESS,
  COLOR_DANGER,
  COLOR_WARNING,
  COLOR_MUTED,
  COLOR_TEXT,
  COLOR_TEXT_PRIMARY,
  COLOR_TEXT_SECONDARY,
  COLOR_TEXT_WHITE,
  COLOR_PANEL,
  COLOR_CARD_BG,
  COLOR_CARD_BORDER,
  COLOR_BORDER,
  COLOR_SURFACE_DANGER,
  COLOR_SURFACE_SUCCESS,
  COLOR_SURFACE_WARNING,
  COLOR_BADGE_GREEN_BG,
  COLOR_BADGE_GREEN_BORDER,
  COLOR_BADGE_RED_BG,
  COLOR_BADGE_RED_BORDER,
  COLOR_BADGE_YELLOW_BG,
  COLOR_BADGE_YELLOW_BORDER,
  COLOR_DISABLED,
  COLOR_ROW_HOVER,
  COLOR_SKELETON_DARK,
  COLOR_SKELETON_LIGHT,
  FONT_MONO,
  FONT_SIZE_XS,
  FONT_SIZE_SM,
  FONT_SIZE_MD,
  FONT_SIZE_LG,
  FONT_SIZE_XL,
  FONT_SIZE_2XL,
  SPACING_XXS,
  SPACING_XS,
  SPACING_SM,
  SPACING_MD,
  SPACING_LG,
  SPACING_XL,
  SPACING_2XL,
  SPACING_3XL,
  RADIUS_SM,
  RADIUS_MD,
  RADIUS_LG,
  RADIUS_XL,
  RADIUS_FULL,
} from "../../shared/theme/colors";

// ── Types ────────────────────────────────────────────────────────────────────

type Signal = "NO TRADE" | "BUY CALL" | "BUY PUT" | "Market Closed";

type ExecutionStatus =
  | "WAITING"
  | "SCANNING"
  | "ANALYZING"
  | "SIGNAL"
  | "RISK RUNNING"
  | "PASS"
  | "FAIL"
  | "APPROVED"
  | "BLOCKED"
  | "ORDER SUBMITTED"
  | "POSITION OPEN"
  | "CLOSED"
  | "—";

interface MetricItem {
  label: string;
  value: string;
  /** Numeric value for the micro progress bar (0-100). Null if N/A. */
  barValue: number | null;
  color: string;
}

// ── Helpers ──────────────────────────────────────────────────────────────────

function getSignal(action: string | undefined, state: string | undefined): Signal {
  if (state === "MARKET_CLOSED") return "Market Closed";
  if (action === "BUY_CALL") return "BUY CALL";
  if (action === "BUY_PUT") return "BUY PUT";
  return "NO TRADE";
}

function signalColor(signal: Signal): string {
  switch (signal) {
    case "BUY CALL": return COLOR_SUCCESS;
    case "BUY PUT": return COLOR_DANGER;
    case "Market Closed": return COLOR_WARNING;
    default: return COLOR_MUTED;
  }
}

function execStatusText(state: string | undefined): ExecutionStatus {
  switch (state) {
    case "MARKET_CLOSED": return "—";
    case "WAITING": return "WAITING";
    case "SCANNING": return "SCANNING";
    case "ANALYZING": return "ANALYZING";
    case "SIGNAL_READY": return "SIGNAL";
    case "RISK_RUNNING": return "RISK RUNNING";
    case "RISK_PASS": return "PASS";
    case "RISK_FAIL": return "FAIL";
    case "ADAPTIVE_PASS": return "PASS";
    case "ADAPTIVE_FAIL": return "FAIL";
    case "AUTO_APPROVED": return "APPROVED";
    case "AUTO_BLOCKED": return "BLOCKED";
    case "ORDER_SUBMITTED": return "ORDER SUBMITTED";
    case "POSITION_OPEN": return "POSITION OPEN";
    case "POSITION_CLOSED": return "CLOSED";
    default: return "—";
  }
}

function execStatusColor(status: ExecutionStatus): string {
  switch (status) {
    case "FAIL":
    case "BLOCKED":
      return COLOR_DANGER;
    case "PASS":
    case "APPROVED":
    case "ORDER SUBMITTED":
    case "POSITION OPEN":
      return COLOR_SUCCESS;
    case "RISK RUNNING":
    case "WAITING":
    case "SIGNAL":
      return COLOR_WARNING;
    default:
      return COLOR_MUTED;
  }
}

function execStatusBg(status: ExecutionStatus): string {
  switch (status) {
    case "FAIL":
    case "BLOCKED":
      return COLOR_SURFACE_DANGER;
    case "PASS":
    case "APPROVED":
    case "ORDER SUBMITTED":
    case "POSITION OPEN":
      return COLOR_SURFACE_SUCCESS;
    case "RISK RUNNING":
    case "WAITING":
    case "SIGNAL":
      return COLOR_SURFACE_WARNING;
    default:
      return COLOR_PANEL;
  }
}

function formatPct(v: number | null | undefined): string {
  if (v == null || !isFinite(v)) return "--";
  return v.toFixed(1) + "%";
}

function formatNum(v: number | null | undefined): string {
  if (v == null || !isFinite(v)) return "--";
  return v.toFixed(1);
}

function formatTime(iso: string | null | undefined): string {
  if (!iso) return "--:--:--";
  try {
    return new Date(iso).toLocaleTimeString("en-IN", { hour12: false });
  } catch {
    return "--:--:--";
  }
}

function traceShort(traceId: string | null | undefined): string {
  if (!traceId) return "--";
  return traceId.length > 16 ? traceId.slice(0, 4) + "..." + traceId.slice(-6) : traceId;
}

function latencyColor(ms: number | null | undefined): string {
  if (ms == null) return COLOR_MUTED;
  if (ms < 30) return COLOR_SUCCESS;
  if (ms < 100) return COLOR_WARNING;
  return COLOR_DANGER;
}

function isFailedState(state: string | undefined): boolean {
  return state === "RISK_FAIL" || state === "ADAPTIVE_FAIL" || state === "AUTO_BLOCKED";
}

/** Get the numeric value for Brain/Scanner from institutionalReasons or confidence */
function getMetricValue(
  labelPrefix: string,
  reasons: InstitutionalReason[] | undefined,
  fallback: number | null
): number | null {
  if (!reasons || reasons.length === 0) return fallback;
  // Try to find a matching reason
  const match = reasons.find(
    (r) => r.label.toLowerCase().includes(labelPrefix.toLowerCase())
  );
  if (match) return match.passed ? 75 : 25;
  return fallback;
}

/** Check if a specific label in institutionalReasons passed */
function getMetricPassFail(
  labelPrefix: string,
  reasons: InstitutionalReason[] | undefined
): "PASS" | "FAIL" | "--" {
  if (!reasons || reasons.length === 0) return "--";
  const match = reasons.find(
    (r) => r.label.toLowerCase().includes(labelPrefix.toLowerCase())
  );
  if (!match) return "--";
  return match.passed ? "PASS" : "FAIL";
}

// ── Sub-Components ───────────────────────────────────────────────────────────

/**
 * MicroProgressBar — Tiny horizontal bar (36px wide) showing a 0-100 value.
 * Used inline within metric cards.
 */
const MicroProgressBar = React.memo(function MicroProgressBar({
  value,
  color,
}: {
  value: number | null;
  color: string;
}): React.ReactElement {
  if (value == null || !isFinite(value)) {
    return React.createElement("div", {
      style: {
        width: "100%",
        height: 3,
        borderRadius: 2,
        background: COLOR_BORDER,
        marginTop: 2,
      },
    });
  }
  const clamped = Math.max(0, Math.min(100, value));
  return React.createElement("div", {
    style: {
      width: "100%",
      height: 3,
      borderRadius: 2,
      background: COLOR_BORDER,
      marginTop: 2,
      overflow: "hidden",
    },
  },
    React.createElement("div", {
      style: {
        width: `${clamped}%`,
        height: "100%",
        borderRadius: 2,
        background: color,
        transition: "width 0.4s ease",
      },
    }),
  );
});

/**
 * StatusPill — Small colored pill for status labels (PASS, FAIL, LIVE, etc.)
 */
const StatusPill = React.memo(function StatusPill({
  text,
  color,
  bg,
  border,
  size = "sm",
}: {
  text: string;
  color: string;
  bg: string;
  border?: string;
  size?: "sm" | "md";
}): React.ReactElement {
  const fontSize = size === "md" ? FONT_SIZE_SM : FONT_SIZE_XS;
  const padding = size === "md" ? `${SPACING_XXS}px ${SPACING_MD}px` : `${SPACING_XXS}px ${SPACING_XS}px`;
  return React.createElement("span", {
    style: {
      display: "inline-flex",
      alignItems: "center",
      background: bg,
      color,
      border: border || `1px solid transparent`,
      borderRadius: RADIUS_FULL,
      padding,
      fontSize,
      fontWeight: 900,
      textTransform: "uppercase",
      letterSpacing: "0.1em",
      lineHeight: 1.4,
      whiteSpace: "nowrap",
    },
  }, text);
});

/**
 * SectionDivider — Thin horizontal divider between card sections
 */
const SectionDivider = React.memo(function SectionDivider(): React.ReactElement {
  return React.createElement("div", {
    style: {
      height: 1,
      background: COLOR_BORDER,
      margin: `${SPACING_SM}px 0`,
      flexShrink: 0,
    },
  });
});

// ═══════════════════════════════════════════════════════════════════════════════
// SECTION 1: HEADER
// ═══════════════════════════════════════════════════════════════════════════════

// Handled by WidgetContainer (title, subtitle, time, LIVE badge, latency)

// ═══════════════════════════════════════════════════════════════════════════════
// SECTION 2: INSTRUMENT
// ═══════════════════════════════════════════════════════════════════════════════

const InstrumentRow = React.memo(function InstrumentRow({
  symbol,
  instrument,
  action,
  loading,
}: {
  symbol: string;
  instrument: Record<string, any> | null | undefined;
  action: string | null | undefined;
  loading: boolean;
}): React.ReactElement {
  const displaySymbol = loading ? "--" : symbol || "—";
  const strike = instrument?.strike ?? "--";
  const expiry = instrument?.expiry ?? "--";
  const optionType = instrument?.option_type ?? (action === "BUY_CALL" ? "CE" : action === "BUY_PUT" ? "PE" : "--");
  const layer = instrument?.layer ?? "--";

  return React.createElement("div", {
    style: {
      flexShrink: 0,
      marginBottom: SPACING_XS,
    },
  },
    // Instrument name row
    React.createElement("div", {
      style: {
        display: "flex",
        alignItems: "baseline",
        justifyContent: "space-between",
        marginBottom: SPACING_XXS,
      },
    },
      React.createElement("span", {
        style: {
          color: loading ? COLOR_MUTED : COLOR_TEXT_WHITE,
          fontSize: FONT_SIZE_XL + 2, // 16px
          fontWeight: 800,
          letterSpacing: "0.04em",
          textTransform: "uppercase",
        },
      }, loading ? "—" : displaySymbol),
      React.createElement(StatusPill, {
        text: `Layer ${layer}`,
        color: COLOR_TEXT_SECONDARY,
        bg: COLOR_PANEL,
        border: `1px solid ${COLOR_BORDER}`,
        size: "sm",
      }),
    ),
    // Detail line
    React.createElement("div", {
      style: {
        display: "flex",
        alignItems: "center",
        gap: SPACING_XS,
        color: loading ? COLOR_MUTED : COLOR_MUTED,
        fontSize: FONT_SIZE_LG, // 11px
        fontWeight: 600,
        letterSpacing: "0.02em",
      },
    },
      React.createElement("span", null, loading ? "--" : String(strike)),
      React.createElement("span", { style: { color: COLOR_BORDER } }, "•"),
      React.createElement("span", null, loading ? "--" : String(expiry)),
      React.createElement("span", { style: { color: COLOR_BORDER } }, "•"),
      React.createElement("span", {
        style: {
          color: optionType === "CE" ? COLOR_SUCCESS : optionType === "PE" ? COLOR_DANGER : COLOR_MUTED,
          fontWeight: 700,
        },
      }, loading ? "--" : optionType),
      React.createElement("span", { style: { color: COLOR_BORDER } }, "•"),
      React.createElement("span", {
        style: { color: action ? signalColor(getSignal(action, undefined)) : COLOR_MUTED, fontWeight: 700 },
      }, loading ? "--" : (action === "BUY_CALL" ? "BUY CALL" : action === "BUY_PUT" ? "BUY PUT" : action || "—")),
    ),
  );
});

// ═══════════════════════════════════════════════════════════════════════════════
// SECTION 3: DECISION — Two-Column (AI SIGNAL | EXECUTION DECISION)
// ═══════════════════════════════════════════════════════════════════════════════

const SignalStrengthBar = React.memo(function SignalStrengthBar({
  value,
  color,
}: {
  value: number | null;
  color: string;
}): React.ReactElement {
  if (value == null) return React.createElement("div", { style: { height: 4 } });
  const clamped = Math.max(0, Math.min(100, value));
  return React.createElement("div", {
    style: {
      width: "100%",
      maxWidth: 160,
      height: 4,
      borderRadius: 2,
      background: COLOR_BORDER,
      overflow: "hidden",
      marginTop: SPACING_XXS,
    },
  },
    React.createElement("div", {
      style: {
        width: `${clamped}%`,
        height: "100%",
        borderRadius: 2,
        background: color,
        transition: "width 0.5s ease",
      },
    }),
  );
});

const DecisionSection = React.memo(function DecisionSection({
  signal,
  signalColorVal,
  action,
  probability,
  confidence,
  execText,
  execColor,
  execBg,
  isRejected,
  rejectedBy,
  loading,
  hasDecision,
  animate,
}: {
  signal: Signal;
  signalColorVal: string;
  action: string | null | undefined;
  probability: number | null;
  confidence: number | null;
  execText: ExecutionStatus;
  execColor: string;
  execBg: string;
  isRejected: boolean;
  rejectedBy: string | null | undefined;
  loading: boolean;
  hasDecision: boolean;
  animate: boolean;
}): React.ReactElement {
  // Signal strength: derive from confidence or probability
  const strength = confidence ?? probability ?? null;

  // Rejection description
  const rejectionDesc = !loading && hasDecision && isRejected
    ? rejectedBy
      ? `Rejected by ${rejectedBy}`
      : "Rejected"
    : null;

  return React.createElement("div", {
    style: {
      display: "flex",
      gap: SPACING_XL,
      flexShrink: 0,
      marginBottom: SPACING_XS,
    },
  },
    // ── LEFT: AI SIGNAL ──────────────────────────────────────────
    React.createElement("div", {
      style: {
        flex: 1,
        display: "flex",
        flexDirection: "column",
        gap: SPACING_XXS,
      },
    },
      React.createElement("div", {
        style: {
          color: COLOR_MUTED,
          fontSize: FONT_SIZE_SM,
          fontWeight: 900,
          textTransform: "uppercase",
          letterSpacing: "0.12em",
          marginBottom: SPACING_XXS,
        },
      }, "AI SIGNAL"),
      React.createElement("div", {
        style: {
          display: "flex",
          alignItems: "center",
          gap: SPACING_SM,
        },
      },
        React.createElement("span", {
          style: {
            color: loading ? COLOR_MUTED : signalColorVal === COLOR_SUCCESS ? COLOR_SUCCESS :
                   signalColorVal === COLOR_DANGER ? COLOR_DANGER : COLOR_MUTED,
            fontSize: FONT_SIZE_2XL, // 16px
            fontWeight: 800,
            letterSpacing: "0.04em",
            transform: animate ? "scale(1.04)" : "scale(1)",
            transition: `transform ${animate ? "0.25s" : "0s"} ease`,
          },
        }, loading ? "—" : signal),
      ),
      React.createElement("div", {
        style: {
          color: COLOR_MUTED,
          fontSize: FONT_SIZE_XS,
          fontWeight: 700,
          letterSpacing: "0.02em",
          marginTop: SPACING_XXS,
        },
      }, `Signal Strength ${strength != null ? strength.toFixed(1) : "--"}`),
      React.createElement(SignalStrengthBar, {
        value: strength,
        color: signalColorVal === COLOR_MUTED ? COLOR_MUTED : signalColorVal,
      }),
    ),

    // ── RIGHT: EXECUTION DECISION (Dominant) ─────────────────────
    React.createElement("div", {
      style: {
        flex: 1.4,
        display: "flex",
        flexDirection: "column",
        gap: SPACING_XXS,
      },
    },
      React.createElement("div", {
        style: {
          color: COLOR_MUTED,
          fontSize: FONT_SIZE_SM,
          fontWeight: 900,
          textTransform: "uppercase",
          letterSpacing: "0.12em",
          marginBottom: SPACING_XXS,
        },
      }, "EXECUTION DECISION"),
      React.createElement("div", {
        style: {
          display: "inline-flex",
          alignItems: "center",
          background: loading ? COLOR_PANEL : execBg,
          border: `1px solid ${loading ? COLOR_BORDER : execColor}`,
          borderRadius: RADIUS_MD,
          padding: `${SPACING_SM}px ${SPACING_LG}px`,
          minHeight: 44,
          transform: animate ? "scale(1.02)" : "scale(1)",
          transition: `transform ${animate ? "0.25s" : "0s"} ease, box-shadow ${animate ? "0.25s" : "0s"} ease`,
          boxShadow: animate && !loading ? `0 0 12px ${execColor}40` : "none",
          maxWidth: "fit-content",
        },
      },
        React.createElement("span", {
          style: {
            color: loading ? COLOR_MUTED : execColor,
            fontSize: 22,
            fontWeight: 900,
            letterSpacing: "0.02em",
            lineHeight: 1.1,
            textTransform: "uppercase",
          },
        }, loading ? "—" : execText),
      ),
      rejectionDesc
        ? React.createElement("div", {
          style: {
            color: COLOR_DANGER,
            fontSize: FONT_SIZE_XS,
            fontWeight: 700,
            letterSpacing: "0.02em",
            marginTop: SPACING_XXS,
          },
        }, rejectionDesc)
        : null,
    ),
  );
});

// ═══════════════════════════════════════════════════════════════════════════════
// SECTION 4: METRICS — 6-Column Grid
// ═══════════════════════════════════════════════════════════════════════════════

const MetricCell = React.memo(function MetricCell({
  label,
  value,
  barValue,
  color,
}: MetricItem): React.ReactElement {
  return React.createElement("div", {
    style: {
      border: `1px solid ${COLOR_BORDER}`,
      borderRadius: RADIUS_SM,
      background: COLOR_PANEL,
      padding: `${SPACING_XS}px ${SPACING_SM}px`,
      display: "flex",
      flexDirection: "column",
      minWidth: 0,
    },
  },
    React.createElement("div", {
      style: {
        color: COLOR_MUTED,
        fontSize: FONT_SIZE_XS,
        fontWeight: 800,
        textTransform: "uppercase",
        letterSpacing: "0.1em",
        marginBottom: SPACING_XXS,
        lineHeight: 1.2,
      },
    }, label),
    React.createElement("div", {
      style: {
        color,
        fontSize: FONT_SIZE_XL + 1, // 15px
        fontWeight: 800,
        lineHeight: 1.1,
        fontVariantNumeric: "tabular-nums",
      },
    }, value),
    React.createElement(MicroProgressBar, { value: barValue, color }),
  );
});

const MetricsGrid = React.memo(function MetricsGrid({
  probability,
  confidence,
  risk,
  adaptive,
  institutionalReasons,
  hasDecision,
}: {
  probability: number | null;
  confidence: number | null;
  risk: string | null | undefined;
  adaptive: string | null | undefined;
  institutionalReasons: InstitutionalReason[] | undefined;
  hasDecision: boolean;
}): React.ReactElement {
  // Derive Brain score from confidence (it's the closest proxy)
  const brainScore = confidence;
  // Derive Scanner score from probability or institutionalReasons
  const scannerScore = probability;

  // Risk display
  const riskUpper = (risk ?? "--").toUpperCase();
  const riskColor = riskUpper === "FAIL" ? COLOR_DANGER : riskUpper === "PASS" ? COLOR_SUCCESS : riskUpper === "RUNNING" ? COLOR_WARNING : COLOR_MUTED;
  const riskBar = riskUpper === "PASS" ? 100 : riskUpper === "FAIL" ? 30 : riskUpper === "RUNNING" ? 50 : null;

  // Liquidity from institutionalReasons or adaptive
  const liquidityStatus = getMetricPassFail("liquidity", institutionalReasons);
  const liquidityDisplay = liquidityStatus !== "--" ? liquidityStatus : (adaptive ?? "--").toUpperCase() === "PASS" ? "PASS" : (adaptive ?? "--").toUpperCase() === "FAIL" ? "FAIL" : "--";
  const liquidityColor = liquidityDisplay === "PASS" ? COLOR_SUCCESS : liquidityDisplay === "FAIL" ? COLOR_DANGER : COLOR_MUTED;
  const liquidityBar = liquidityDisplay === "PASS" ? 100 : liquidityDisplay === "FAIL" ? 25 : null;

  const metrics: MetricItem[] = [
    {
      label: "Probability",
      value: hasDecision ? formatPct(probability) : "--",
      barValue: probability ?? null,
      color: probability != null && probability >= 60 ? COLOR_SUCCESS : probability != null && probability >= 40 ? COLOR_WARNING : probability != null ? COLOR_DANGER : COLOR_MUTED,
    },
    {
      label: "Brain",
      value: hasDecision ? formatNum(brainScore) : "--",
      barValue: brainScore ?? null,
      color: brainScore != null && brainScore >= 70 ? COLOR_SUCCESS : brainScore != null && brainScore >= 40 ? COLOR_WARNING : brainScore != null ? COLOR_DANGER : COLOR_MUTED,
    },
    {
      label: "Confidence",
      value: hasDecision ? formatPct(confidence) : "--",
      barValue: confidence ?? null,
      color: confidence != null && confidence >= 60 ? COLOR_SUCCESS : confidence != null && confidence >= 40 ? COLOR_WARNING : confidence != null ? COLOR_DANGER : COLOR_MUTED,
    },
    {
      label: "Scanner",
      value: hasDecision ? formatNum(scannerScore) : "--",
      barValue: scannerScore ?? null,
      color: scannerScore != null && scannerScore >= 70 ? COLOR_SUCCESS : scannerScore != null && scannerScore >= 40 ? COLOR_WARNING : scannerScore != null ? COLOR_DANGER : COLOR_MUTED,
    },
    {
      label: "Risk",
      value: hasDecision ? riskUpper : "--",
      barValue: riskBar,
      color: riskColor,
    },
    {
      label: "Liquidity",
      value: hasDecision ? liquidityDisplay : "--",
      barValue: liquidityBar,
      color: liquidityColor,
    },
  ];

  return React.createElement("div", {
    style: {
      display: "grid",
      gridTemplateColumns: "repeat(6, 1fr)",
      gap: SPACING_XS,
      flexShrink: 0,
      marginBottom: SPACING_XS,
    },
  },
    ...metrics.map((m) =>
      React.createElement(MetricCell, {
        key: m.label,
        label: m.label,
        value: m.value,
        barValue: m.barValue,
        color: m.color,
      })
    ),
  );
});

// ═══════════════════════════════════════════════════════════════════════════════
// SECTION 5: PIPELINE — Visual Workflow
// ═══════════════════════════════════════════════════════════════════════════════

interface PipelineStage {
  id: string;
  label: string;
  status: "completed" | "running" | "rejected" | "waiting" | "skipped";
}

function derivePipelineStages(state: string | undefined): PipelineStage[] {
  const stages: PipelineStage[] = [
    { id: "scanner", label: "Scanner", status: "waiting" },
    { id: "probability", label: "Probability", status: "waiting" },
    { id: "brain", label: "Brain", status: "waiting" },
    { id: "risk", label: "Risk", status: "waiting" },
    { id: "capital", label: "Capital", status: "waiting" },
    { id: "broker", label: "Broker", status: "waiting" },
  ];

  if (!state) return stages;

  const stateOrder: Record<string, number> = {
    "MARKET_CLOSED": -1,
    "WAITING": 0,
    "SCANNING": 1,
    "ANALYZING": 2,
    "SIGNAL_READY": 3,
    "RISK_RUNNING": 4,
    "RISK_PASS": 4,
    "RISK_FAIL": 4,
    "ADAPTIVE_PASS": 5,
    "ADAPTIVE_FAIL": 5,
    "AUTO_APPROVED": 6,
    "AUTO_BLOCKED": 5,
    "ORDER_SUBMITTED": 6,
    "POSITION_OPEN": 6,
    "POSITION_CLOSED": -1,
  };

  const currentIdx = stateOrder[state] ?? 0;

  // Set completed for stages before current
  for (let i = 0; i < stages.length; i++) {
    if (i < currentIdx) {
      stages[i].status = "completed";
    } else if (i === currentIdx) {
      if (state === "RISK_FAIL" || state === "ADAPTIVE_FAIL" || state === "AUTO_BLOCKED") {
        stages[i].status = "rejected";
      } else {
        stages[i].status = "running";
      }
    } else {
      stages[i].status = "waiting";
    }
  }

  return stages;
}

function stageColor(status: PipelineStage["status"]): string {
  switch (status) {
    case "completed": return COLOR_SUCCESS;
    case "rejected": return COLOR_DANGER;
    case "running": return COLOR_WARNING;
    case "waiting": return COLOR_DISABLED;
    case "skipped": return COLOR_MUTED;
  }
}

function stageIcon(status: PipelineStage["status"]): string {
  switch (status) {
    case "completed": return "✓";
    case "rejected": return "✗";
    case "running": return "⟳";
    case "waiting": return "○";
    case "skipped": return "—";
  }
}

const PipelineBar = React.memo(function PipelineBar({
  state,
  totalStages = 9,
  completedStages,
}: {
  state: string | undefined;
  totalStages?: number;
  completedStages?: number;
}): React.ReactElement {
  const stages = useMemo(() => derivePipelineStages(state), [state]);
  const completed = completedStages ?? stages.filter((s) => s.status === "completed" || s.status === "rejected").length;

  return React.createElement("div", {
    style: {
      flexShrink: 0,
      marginBottom: SPACING_XS,
    },
  },
    // Header
    React.createElement("div", {
      style: {
        display: "flex",
        justifyContent: "space-between",
        alignItems: "center",
        marginBottom: SPACING_XS,
      },
    },
      React.createElement("span", {
        style: {
          color: COLOR_MUTED,
          fontSize: FONT_SIZE_XS,
          fontWeight: 900,
          textTransform: "uppercase",
          letterSpacing: "0.12em",
        },
      }, "CURRENT PIPELINE"),
      React.createElement("span", {
        style: {
          color: COLOR_MUTED,
          fontSize: FONT_SIZE_XS,
          fontWeight: 900,
          fontFamily: FONT_MONO,
        },
      }, `${completed}/${totalStages}`),
    ),
    // Pipeline stages
    React.createElement("div", {
      style: {
        display: "flex",
        alignItems: "center",
        gap: 0,
        overflow: "hidden",
      },
    },
      ...stages.flatMap((stage, idx) => {
        const sc = stageColor(stage.status);
        const elements: React.ReactElement[] = [];

        // Stage pill
        elements.push(
          React.createElement("div", {
            key: stage.id,
            style: {
              display: "flex",
              alignItems: "center",
              gap: SPACING_XXS,
              padding: `${SPACING_XXS}px ${SPACING_XS}px`,
              background: stage.status === "running" ? `${COLOR_WARNING}15` :
                          stage.status === "rejected" ? `${COLOR_DANGER}15` :
                          "transparent",
              border: stage.status === "running" ? `1px solid ${COLOR_WARNING}40` :
                      stage.status === "rejected" ? `1px solid ${COLOR_DANGER}40` :
                      "none",
              borderRadius: RADIUS_SM,
              minWidth: 0,
              flexShrink: 0,
            },
          },
            React.createElement("span", {
              style: {
                color: sc,
                fontSize: FONT_SIZE_XS,
                fontWeight: 800,
                fontFamily: FONT_MONO,
                lineHeight: 1,
              },
            }, stageIcon(stage.status)),
            React.createElement("span", {
              style: {
                color: stage.status === "waiting" ? COLOR_DISABLED : COLOR_TEXT_SECONDARY,
                fontSize: FONT_SIZE_XS,
                fontWeight: 700,
                textTransform: "uppercase",
                letterSpacing: "0.04em",
                lineHeight: 1,
              },
            }, stage.label),
          ),
        );

        // Connector arrow
        if (idx < stages.length - 1) {
          elements.push(
            React.createElement("span", {
              key: `${stage.id}-arrow`,
              style: {
                color: COLOR_DISABLED,
                fontSize: FONT_SIZE_XS,
                fontWeight: 600,
                margin: `0 ${SPACING_XXS}px`,
                lineHeight: 1,
                flexShrink: 0,
              },
            }, "─►"),
          );
        }

        return elements;
      }),
    ),
  );
});

// ═══════════════════════════════════════════════════════════════════════════════
// SECTION 6: REJECTION DETAILS — Red-Tinted Banner
// ═══════════════════════════════════════════════════════════════════════════════

function formatReasons(reasons: InstitutionalReason[]): string {
  return reasons.map((r) => r.label).join(", ");
}

const RejectionOrReasonPanel = React.memo(function RejectionOrReasonPanel({
  isRejected,
  rejectedBy,
  rejectionRule,
  rejectionReason,
  institutionalReasons,
}: {
  isRejected: boolean;
  rejectedBy: string | null | undefined;
  rejectionRule: string | null | undefined;
  rejectionReason: string | null | undefined;
  institutionalReasons: InstitutionalReason[] | undefined;
}): React.ReactElement | null {
  // Mode 1: Rejection details (when blocked by risk/adaptive)
  if (isRejected) {
    return React.createElement("div", {
      style: {
        borderLeft: `3px solid ${COLOR_DANGER}`,
        background: COLOR_SURFACE_DANGER,
        borderRadius: RADIUS_SM,
        padding: `${SPACING_SM}px ${SPACING_MD}px`,
        marginBottom: SPACING_XS,
        flexShrink: 0,
      },
    },
      React.createElement("div", {
        style: {
          display: "flex",
          alignItems: "center",
          gap: SPACING_XS,
          marginBottom: SPACING_XS,
        },
      },
        React.createElement("span", { style: { color: COLOR_DANGER, fontSize: FONT_SIZE_SM, fontWeight: 900, lineHeight: 1 } }, "⚠"),
        React.createElement("span", {
          style: {
            color: COLOR_DANGER,
            fontSize: FONT_SIZE_XS,
            fontWeight: 900,
            textTransform: "uppercase",
            letterSpacing: "0.12em",
          },
        }, "REJECTION DETAILS"),
      ),
      React.createElement("div", {
        style: {
          display: "grid",
          gridTemplateColumns: "auto 1fr",
          gap: `${SPACING_XXS}px ${SPACING_SM}px`,
          fontSize: FONT_SIZE_SM,
          fontFamily: FONT_MONO,
        },
      },
        rejectedBy
          ? [
              React.createElement("span", { key: "sl", style: { color: COLOR_MUTED, fontWeight: 700 } }, "Stage :"),
              React.createElement("span", { key: "sv", style: { color: COLOR_TEXT_SECONDARY, fontWeight: 700 } }, rejectedBy),
            ]
          : null,
        rejectionRule
          ? [
              React.createElement("span", { key: "rl", style: { color: COLOR_MUTED, fontWeight: 700 } }, "Rule  :"),
              React.createElement("span", { key: "rv", style: { color: COLOR_WARNING, fontWeight: 700 } }, rejectionRule),
            ]
          : null,
        rejectionReason
          ? [
              React.createElement("span", { key: "rnl", style: { color: COLOR_MUTED, fontWeight: 700 } }, "Reason:"),
              React.createElement("span", { key: "rnv", style: { color: COLOR_TEXT_SECONDARY } }, rejectionReason),
            ]
          : null,
        // Fallback: show institutional reasons if no specific rejection fields
        !rejectionReason && institutionalReasons && institutionalReasons.length > 0
          ? [
              React.createElement("span", { key: "irl", style: { color: COLOR_MUTED, fontWeight: 700 } }, "Info :"),
              React.createElement("span", { key: "irv", style: { color: COLOR_TEXT_SECONDARY } }, formatReasons(institutionalReasons)),
            ]
          : null,
      ),
    );
  }

  // Mode 2: Institutional reasons (info panel, when not rejected but reasons exist)
  if (institutionalReasons && institutionalReasons.length > 0) {
    const allPassed = institutionalReasons.every((r) => r.passed);
    const borderColor = allPassed ? COLOR_SUCCESS : COLOR_WARNING;
    const bgColor = allPassed ? COLOR_SURFACE_SUCCESS : COLOR_SURFACE_WARNING;
    const headerColor = allPassed ? COLOR_SUCCESS : COLOR_WARNING;

    return React.createElement("div", {
      style: {
        borderLeft: `3px solid ${borderColor}`,
        background: bgColor,
        borderRadius: RADIUS_SM,
        padding: `${SPACING_SM}px ${SPACING_MD}px`,
        marginBottom: SPACING_XS,
        flexShrink: 0,
      },
    },
      React.createElement("div", {
        style: {
          display: "flex",
          alignItems: "center",
          gap: SPACING_XS,
        },
      },
        React.createElement("span", { style: { color: headerColor, fontSize: FONT_SIZE_SM, fontWeight: 900, lineHeight: 1 } },
          allPassed ? "✓" : "ℹ"),
        React.createElement("span", {
          style: {
            color: headerColor,
            fontSize: FONT_SIZE_XS,
            fontWeight: 900,
            textTransform: "uppercase",
            letterSpacing: "0.12em",
          },
        }, "INSTITUTIONAL REASONS"),
      ),
      React.createElement("div", {
        style: {
          color: COLOR_TEXT_SECONDARY,
          fontSize: FONT_SIZE_SM,
          fontWeight: 600,
          marginTop: SPACING_XXS,
        },
      }, formatReasons(institutionalReasons)),
    );
  }

  return null;
});

// ═══════════════════════════════════════════════════════════════════════════════
// SECTION 7: DIAGNOSTICS FOOTER
// ═══════════════════════════════════════════════════════════════════════════════

const DiagnosticsFooter = React.memo(function DiagnosticsFooter({
  traceId,
  latencyMs,
  event,
  layer,
  modelVersion,
}: {
  traceId: string | null | undefined;
  latencyMs: number | null | undefined;
  event: string | null | undefined;
  layer: string | null | undefined;
  modelVersion?: string | null | undefined;
}): React.ReactElement {
  const lColor = latencyColor(latencyMs);
  const lText = latencyMs != null ? `${latencyMs}ms` : "--";

  return React.createElement("div", {
    style: {
      display: "flex",
      alignItems: "center",
      gap: SPACING_XL,
      paddingTop: SPACING_XS,
      borderTop: `1px solid ${COLOR_BORDER}`,
      flexShrink: 0,
      minHeight: 24,
    },
  },
    React.createElement("div", {
      style: {
        display: "flex",
        alignItems: "center",
        gap: SPACING_XS,
        fontFamily: FONT_MONO,
        fontSize: FONT_SIZE_XS,
        color: COLOR_MUTED,
        fontWeight: 600,
        whiteSpace: "nowrap",
        overflow: "hidden",
        textOverflow: "ellipsis",
      },
    },
      React.createElement("span", { style: { fontWeight: 700 } }, "Trace :"),
      React.createElement("span", { style: { color: COLOR_TEXT_SECONDARY } }, traceShort(traceId)),
    ),
    React.createElement("div", {
      style: {
        display: "flex",
        alignItems: "center",
        gap: SPACING_XS,
        fontFamily: FONT_MONO,
        fontSize: FONT_SIZE_XS,
        color: COLOR_MUTED,
        fontWeight: 600,
        whiteSpace: "nowrap",
      },
    },
      React.createElement("span", { style: { fontWeight: 700 } }, "Lat   :"),
      React.createElement("span", { style: { color: lColor, fontWeight: 800 } }, lText),
    ),
    React.createElement("div", {
      style: {
        display: "flex",
        alignItems: "center",
        gap: SPACING_XS,
        fontFamily: FONT_MONO,
        fontSize: FONT_SIZE_XS,
        color: COLOR_MUTED,
        fontWeight: 600,
        whiteSpace: "nowrap",
      },
    },
      React.createElement("span", { style: { fontWeight: 700 } }, "Event :"),
      React.createElement("span", { style: { color: COLOR_TEXT_SECONDARY } }, event ?? "--"),
    ),
    layer
      ? React.createElement("div", {
        style: {
          display: "flex",
          alignItems: "center",
          gap: SPACING_XS,
          fontFamily: FONT_MONO,
          fontSize: FONT_SIZE_XS,
          color: COLOR_MUTED,
          fontWeight: 600,
          whiteSpace: "nowrap",
          marginLeft: "auto",
        },
      },
        React.createElement("span", { style: { fontWeight: 700 } }, "L"),
        React.createElement("span", { style: { color: COLOR_TEXT_SECONDARY } }, layer),
      )
      : null,
    modelVersion
      ? React.createElement("div", {
        style: {
          display: "flex",
          alignItems: "center",
          gap: SPACING_XS,
          fontFamily: FONT_MONO,
          fontSize: FONT_SIZE_XS,
          color: COLOR_MUTED,
          fontWeight: 600,
          whiteSpace: "nowrap",
        },
      },
        React.createElement("span", { style: { fontWeight: 700 } }, "v"),
        React.createElement("span", { style: { color: COLOR_TEXT_SECONDARY } }, modelVersion),
      )
      : null,
  );
});

// ── usePrevious helper ───────────────────────────────────────────────────────

function usePrevious<T>(value: T): T | null {
  const ref = useRef<T | null>(null);
  useEffect(() => {
    ref.current = value;
  }, [value]);
  return ref.current;
}

// ═══════════════════════════════════════════════════════════════════════════════
// MAIN COMPONENT — CurrentDecisionCard
// ═══════════════════════════════════════════════════════════════════════════════

export default function CurrentDecisionCard() {
  const { data: decision, loading, error } = useCurrentDecision();
  const connection = useMarketStreamConnection();
  const connectionState = connection.isConnected ? "connected" : "disconnected";

  // ── Derived values ──────────────────────────────────────────────
  const signal = useMemo(() => getSignal(decision?.action, decision?.state), [decision]);
  const color = useMemo(() => signalColor(signal), [signal]);
  const probability = decision?.probability ?? null;
  const confidence = decision?.confidence ?? null;
  const execText = useMemo(() => execStatusText(decision?.state), [decision]);
  const execColor = useMemo(() => execStatusColor(execText), [execText]);
  const execBg = useMemo(() => execStatusBg(execText), [execText]);
  const isMarketClosed = decision?.state === "MARKET_CLOSED";
  const isEmpty = !loading && !decision;
  const hasDecision = !!decision;

  // Transition animation
  const previousState = usePrevious(decision?.state);
  const [animate, setAnimate] = useState(false);

  useEffect(() => {
    if (previousState && previousState !== decision?.state) {
      setAnimate(true);
      const timer = setTimeout(() => setAnimate(false), 600);
      return () => clearTimeout(timer);
    }
  }, [decision?.state, previousState]);

  // ── Rejection state ─────────────────────────────────────────────
  const isRejected = useMemo(() => isFailedState(decision?.state), [decision]);
  const rejectedBy = decision?.rejectedBy ?? null;
  const rejectionReason = decision?.rejectionReason ?? null;
  const rejectionRule = decision?.rejectionRule ?? null;
  const traceId = decision?.traceId ?? null;

  // ── Instrument ──────────────────────────────────────────────────
  const instrument = decision?.instrument ?? null;
  const symbol = decision?.symbol ?? "—";
  const action = decision?.action ?? null;

  // ── Derived event name ──────────────────────────────────────────
  const derivedEvent = useMemo(() => {
    if (!decision?.state) return null;
    const eventMap: Record<string, string> = {
      "SIGNAL_READY": "SIGNAL_GEN",
      "RISK_RUNNING": "RISK_EVAL",
      "RISK_PASS": "RISK_PASS",
      "RISK_FAIL": "RISK_FAIL",
      "ADAPTIVE_PASS": "ADAPT_OK",
      "ADAPTIVE_FAIL": "ADAPT_FAIL",
      "AUTO_APPROVED": "AUTO_APP",
      "AUTO_BLOCKED": "AUTO_BLK",
      "ORDER_SUBMITTED": "ORDER_SUB",
      "POSITION_OPEN": "POS_OPEN",
    };
    return eventMap[decision.state] ?? decision.state;
  }, [decision]);

  // ── Layer ───────────────────────────────────────────────────────
  const layer = instrument?.layer ?? null;

  // ── Build content tree ──────────────────────────────────────────
  const content = React.createElement("div", {
    style: {
      height: "100%",
      display: "flex",
      flexDirection: "column",
      overflow: "hidden",
      gap: 0,
    },
  },
    // Section 2: Instrument
    React.createElement(InstrumentRow, {
      symbol,
      instrument,
      action,
      loading,
    }),

// Section 3: Decision (AI Signal | Execution Decision)
    React.createElement(DecisionSection, {
      signal,
      signalColorVal: color,
      action,
      probability,
      confidence,
      execText,
      execColor,
      execBg,
      isRejected,
      rejectedBy,
      loading,
      hasDecision,
      animate,
    }),

    React.createElement(SectionDivider, null),

    // Section 4: Metrics (6-column grid)
    React.createElement(MetricsGrid, {
      probability,
      confidence,
      risk: decision?.risk,
      adaptive: decision?.adaptive,
      institutionalReasons: decision?.institutionalReasons,
      hasDecision,
    }),

    // Section 5: Pipeline
    React.createElement(PipelineBar, {
      state: decision?.state,
    }),

// Section 6: Rejection Details / Institutional Reasons (conditional)
    React.createElement(RejectionOrReasonPanel, {
      isRejected: isRejected && hasDecision,
      rejectedBy,
      rejectionRule,
      rejectionReason,
      institutionalReasons: decision?.institutionalReasons,
    }),

    // Spacer to push footer down
    React.createElement("div", { style: { flex: 1, minHeight: 0 } }),

    // Section 7: Diagnostics Footer
    React.createElement(DiagnosticsFooter, {
      traceId,
      latencyMs: decision?.latencyMs,
      event: derivedEvent,
      layer: layer != null ? String(layer) : null,
      modelVersion: instrument?.model_version ?? null,
    }),
  );

  const widgetBody = React.createElement(WidgetBody, {
    loading: loading && !decision,
    empty: isEmpty,
    error: error ?? undefined,
    children: content,
  } as any);

  return React.createElement(
    WidgetContainer,
    {
      title: "Current Decision",
      subtitle: "AI trade recommendation",
      connectionState,
      latency: decision?.latencyMs ?? undefined,
      lastUpdated: decision?.lastUpdated
        ? Date.parse(decision.lastUpdated)
        : undefined,
      children: widgetBody,
    } as any,
  );
}

