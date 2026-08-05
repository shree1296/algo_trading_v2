import { useMemo, type JSX } from "react";
import {
  AlertTriangle,
  ArrowDownRight,
  ArrowUpRight,
  Brain,
  Target,
  Loader2,
} from "lucide-react";

import { useCurrentDecision } from "../Hooks/useCurrentDecision";
import { Theme } from "../Theme/theme";

/** Friendly display for a nullable number — shows "--" if null/invalid. */
function fmt(v: number | null | undefined, suffix = "%"): string {
  if (v == null || !isFinite(v)) return "--";
  return `${v.toFixed(1)}${suffix}`;
}

/** Human-readable version of the status field. */
function statusLabel(status: string | undefined): string {
  switch (status) {
    case "CONNECTING":
      return "CONNECTING";
    case "OFFLINE":
      return "OFFLINE";
    case "PROCESSING":
      return "PROCESSING";
    case "LIVE":
      return "LIVE";
    case "MARKET_CLOSED":
      return "MARKET CLOSED";
    case "STALE":
      return "STALE";
    case "ERROR":
      return "ERROR";
    default:
      return status ?? "WAITING";
  }
}

/** Signal display based on status and action. */
function getSignalDisplay(
  status: string | undefined,
  action: string | undefined
): { label: string; color: string; icon: JSX.Element | null } {
  const defaultIcon = <AlertTriangle size={16} />;

  switch (status) {
    case "LIVE":
      if (action === "BUY_CALL") {
        return {
          label: "BUY CALL",
          color: "#22C55E",
          icon: <ArrowUpRight size={16} />,
        };
      }
      if (action === "BUY_PUT") {
        return {
          label: "BUY PUT",
          color: "#EF4444",
          icon: <ArrowDownRight size={16} />,
        };
      }
      return {
        label: "NO TRADE",
        color: "#94A3B8",
        icon: defaultIcon,
      };
    case "PROCESSING":
      return {
        label: "PROCESSING",
        color: "#F59E0B",
        icon: <Loader2 size={16} className="animate-spin" />,
      };
    case "CONNECTING":
      return {
        label: "CONNECTING",
        color: "#3B82F6",
        icon: <Loader2 size={16} className="animate-spin" />,
      };
    case "OFFLINE":
      return {
        label: "OFFLINE",
        color: "#EF4444",
        icon: <AlertTriangle size={16} />,
      };
    case "MARKET_CLOSED":
      return {
        label: "MARKET CLOSED",
        color: "#94A3B8",
        icon: <AlertTriangle size={16} />,
      };
    case "STALE":
      return {
        label: "STALE",
        color: "#F59E0B",
        icon: <AlertTriangle size={16} />,
      };
    case "ERROR":
      return {
        label: "ERROR",
        color: "#EF4444",
        icon: <AlertTriangle size={16} />,
      };
    default:
      return {
        label: "WAITING",
        color: "#94A3B8",
        icon: defaultIcon,
      };
  }
}

export default function CurrentDecision() {
  const { data: decision, loading, error, connected, isStale } = useCurrentDecision();

  const status = decision?.status ?? "CONNECTING";

  const { label: signalLabel, color: signalColor, icon: signalIcon } = useMemo(
    () => getSignalDisplay(status, decision?.action),
    [status, decision?.action]
  );

  const showProbability = status === "LIVE";

  // ── State handlers ──────────────────────────────────────────────
  if (error) {
    return (
      <section className={Theme.card} style={{ height: 320, display: "flex", flexDirection: "column", padding: 18 }}>
        <div style={{ flex: 1, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", color: "#EF4444" }}>
          <AlertTriangle size={32} style={{ marginBottom: 12 }} />
          <div style={{ fontWeight: 800, fontSize: 16, marginBottom: 4 }}>ERROR</div>
          <div style={{ fontSize: 12, color: "#94A3B8", textAlign: "center" }}>
            Unable to retrieve decision.
            <br />
            Retrying...
          </div>
        </div>
      </section>
    );
  }

  if (!connected) {
    return (
      <section className={Theme.card} style={{ height: 320, display: "flex", flexDirection: "column", padding: 18 }}>
        <div style={{ flex: 1, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", color: "#94A3B8" }}>
          <AlertTriangle size={32} style={{ marginBottom: 12 }} />
          <div style={{ fontWeight: 800, fontSize: 16, marginBottom: 4 }}>OFFLINE</div>
          <div style={{ fontSize: 12, color: "#64748B", textAlign: "center" }}>
            Decision Service Offline
          </div>
        </div>
      </section>
    );
  }

  if (isStale) {
    return (
      <section className={Theme.card} style={{ height: 320, display: "flex", flexDirection: "column", padding: 18 }}>
        <div style={{ flex: 1, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", color: "#F59E0B" }}>
          <AlertTriangle size={32} style={{ marginBottom: 12 }} />
          <div style={{ fontWeight: 800, fontSize: 16, marginBottom: 4 }}>Signal Expired</div>
          <div style={{ fontSize: 12, color: "#94A3B8", textAlign: "center" }}>
            Waiting for fresh scan...
          </div>
        </div>
      </section>
    );
  }

  if (loading || !decision) {
    return (
      <section className={Theme.card} style={{ height: 320, display: "flex", flexDirection: "column", padding: 18 }}>
        <div style={{ flex: 1, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", color: "#3B82F6" }}>
          <Loader2 size={32} className="animate-spin" style={{ marginBottom: 12 }} />
          <div style={{ fontWeight: 800, fontSize: 16, marginBottom: 4 }}>CONNECTING</div>
          <div style={{ fontSize: 12, color: "#94A3B8", textAlign: "center" }}>
            Connecting to Decision Service...
          </div>
        </div>
      </section>
    );
  }

  // ── Live / Processed data ──────────────────────────────────────

  return (
    <section
      className={Theme.card}
      style={{
        height: 320,
        display: "flex",
        flexDirection: "column",
        padding: 18,
        overflow: "hidden",
      }}
    >
      {/* HEADER */}
      <header
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          marginBottom: 12,
        }}
      >
        <h3 className={Theme.cardTitle}>Current Decision</h3>

        <div
          className={Theme.badge}
          style={{
            background: `${signalColor}20`,
            color: signalColor,
            fontSize: 10,
            padding: "2px 8px",
          }}
        >
          {statusLabel(status)}
        </div>
      </header>

      {/* SIGNAL */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: 10,
          marginBottom: 14,
        }}
      >
        <div
          style={{
            width: 42,
            height: 42,
            borderRadius: 12,
            background: `${signalColor}20`,
            color: signalColor,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
          }}
        >
          {signalIcon}
        </div>

        <div>
          <div
            style={{
              color: "#94A3B8",
              fontSize: 11,
              textTransform: "uppercase",
              fontWeight: 700,
            }}
          >
            Signal
          </div>

          <div
            style={{
              color: signalColor,
              fontSize: 20,
              fontWeight: 800,
            }}
          >
            {signalLabel}
          </div>
        </div>
      </div>

      {/* KPIs — only show probability/confidence when LIVE */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "1fr 1fr",
          gap: 10,
          marginBottom: 14,
        }}
      >
        <Metric
          title="Probability"
          value={showProbability ? fmt(decision.probability) : "--"}
        />
        <Metric
          title="Confidence"
          value={showProbability ? fmt(decision.confidence) : "--"}
        />
      </div>

      {/* Institutional Reasons / Status */}
      <div
        style={{
          flex: 1,
          border: "1px solid #1E293B",
          borderRadius: 12,
          background: "#050A14",
          padding: 12,
          overflowY: "auto",
        }}
      >
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 6,
            color: "#94A3B8",
            fontSize: 11,
            fontWeight: 700,
            textTransform: "uppercase",
            marginBottom: 10,
          }}
        >
          <Brain size={13} />
          Institutional Reasons
        </div>

        {decision?.institutionalReasons && decision.institutionalReasons.length > 0 ? (
          decision.institutionalReasons.map((reason, idx: number) => (
            <div
              key={idx}
              style={{
                display: "flex",
                gap: 6,
                marginBottom: 8,
                fontSize: 12,
                color: "#CBD5E1",
              }}
            >
              <Target
                size={12}
                style={{
                  color: reason.passed ? "#22C55E" : "#EF4444",
                  marginTop: 2,
                  flexShrink: 0,
                }}
              />
              <span>{reason.label}</span>
            </div>
          ))
        ) : (
          <div
            style={{
              color: "#64748B",
              fontSize: 11,
              fontStyle: "italic",
            }}
          >
            {status === "CONNECTING"
              ? "Connecting to Decision Service..."
              : status === "OFFLINE"
                ? "Decision Service unavailable."
                : status === "PROCESSING"
                  ? "Scanner is evaluating market..."
                  : status === "STALE"
                    ? "Previous signal expired. Waiting for fresh analysis."
                    : status === "MARKET_CLOSED"
                      ? "Waiting for market open."
                      : status === "ERROR"
                        ? "Unable to retrieve current decision."
                        : "No qualifying opportunity found."}
          </div>
        )}
      </div>
    </section>
  );
}

function Metric({
  title,
  value,
}: {
  title: string;
  value: string;
}) {
  return (
    <div
      style={{
        background: "#050A14",
        border: "1px solid #1E293B",
        borderRadius: 10,
        padding: 10,
      }}
    >
      <div
        style={{
          color: "#94A3B8",
          fontSize: 10,
          textTransform: "uppercase",
          marginBottom: 4,
          fontWeight: 700,
        }}
      >
        {title}
      </div>

      <div
        style={{
          color: "#F8FAFC",
          fontWeight: 800,
          fontSize: 16,
        }}
      >
        {value}
      </div>
    </div>
  );
}