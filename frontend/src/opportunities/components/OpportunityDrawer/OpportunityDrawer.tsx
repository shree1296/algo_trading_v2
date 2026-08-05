import { memo } from "react";
import { useOpportunityDetails } from "../../hooks/useOpportunityDetails";
import AIExplanation from "../AIExplanation/AIExplanation";
import RiskMetrics from "../RiskMetrics/RiskMetrics";
import TechnicalSnapshot from "../TechnicalSnapshot/TechnicalSnapshot";
import SupportingSignals from "../SupportingSignals/SupportingSignals";
import ContradictingSignals from "../ContradictingSignals/ContradictingSignals";
import HistoricalPerformance from "../HistoricalPerformance/HistoricalPerformance";
import ExecutionReadiness from "../ExecutionReadiness/ExecutionReadiness";

interface Props {
  opportunityId: string | null;
  onClose: () => void;
}

function fmtMoney(v: number | null | undefined): string {
  if (v == null || !isFinite(v)) return "--";
  return `₹${v.toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;
}

function fmtPct(v: number | null | undefined): string {
  if (v == null || !isFinite(v)) return "--";
  return `${v.toFixed(1)}%`;
}

const _OpportunityDrawer = memo(function OpportunityDrawer({ opportunityId, onClose }: Props) {
  const { detail, risk, technical, history, execution, loading, error } = useOpportunityDetails(opportunityId);

  if (!opportunityId) return null;

  return (
    <div
      style={{
        width: 420,
        minWidth: 420,
        background: "#0B1220",
        borderLeft: "1px solid #262F3D",
        overflowY: "auto",
        display: "flex",
        flexDirection: "column",
      }}
    >
      {/* Header */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          padding: "12px 14px",
          borderBottom: "1px solid #262F3D",
          flexShrink: 0,
        }}
      >
        <div style={{ color: "#F8FAFC", fontSize: 13, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em" }}>
          Opportunity Details
        </div>
        <button
          onClick={onClose}
          style={{
            background: "transparent",
            border: "1px solid #262F3D",
            color: "#94A3B8",
            borderRadius: 6,
            padding: "4px 10px",
            cursor: "pointer",
            fontSize: 10,
            fontWeight: 700,
          }}
        >
          × Close
        </button>
      </div>

      {loading && (
        <div style={{ padding: 30, color: "#64748B", fontSize: 12, textAlign: "center" }}>
          Loading details...
        </div>
      )}

      {error && (
        <div style={{ padding: 30, color: "#EF4444", fontSize: 12, textAlign: "center" }}>
          {error}
        </div>
      )}

      {!loading && !error && detail && (
        <div style={{ padding: "10px 14px", display: "flex", flexDirection: "column", gap: 12 }}>
          {/* Section A — Summary */}
          <Section title="Opportunity Summary">
            <Row label="Symbol" value={detail.summary.symbol} />
            <Row label="Instrument" value={detail.summary.instrument} />
            <Row label="Expiry" value={detail.summary.expiry} />
            <Row label="Current Price" value={fmtMoney(detail.summary.currentPrice)} />
            <Row label="Direction" value={detail.summary.direction} valueColor={detail.summary.direction === "Bullish" ? "#22C55E" : detail.summary.direction === "Bearish" ? "#EF4444" : "#94A3B8"} />
            <Row label="Strategy" value={detail.summary.strategy} />
            <Row label="Rank" value={`#${detail.summary.rank}`} />
            <Row label="Recommendation" value={detail.summary.recommendation} valueColor={detail.summary.recommendation === "BUY" ? "#22C55E" : detail.summary.recommendation === "SELL" ? "#EF4444" : "#F59E0B"} />
            <Row label="Confidence" value={fmtPct(detail.summary.confidence)} valueColor={detail.summary.confidence >= 90 ? "#22C55E" : detail.summary.confidence >= 80 ? "#3B82F6" : "#F59E0B"} />
            <Row label="Expected Value" value={fmtPct(detail.summary.expectedValue)} />
          </Section>

          {/* Section B — AI Explanation */}
          <Section title="AI Explanation">
            <AIExplanation explanation={detail.aiExplanation} />
          </Section>

          {/* Section C — Risk Metrics */}
          {risk && (
            <Section title="Risk Metrics">
              <RiskMetrics risk={risk} />
            </Section>
          )}

          {/* Section D — Technical Snapshot */}
          {technical && (
            <Section title="Technical Snapshot">
              <TechnicalSnapshot technical={technical} />
            </Section>
          )}

          {/* Section E — Supporting Signals */}
          <Section title="Supporting Signals">
            <SupportingSignals signals={detail.supportingSignals} />
          </Section>

          {/* Section F — Contradicting Signals */}
          {detail.contradictingSignals && (
            <Section title="Contradicting Signals">
              <ContradictingSignals signals={detail.contradictingSignals} />
            </Section>
          )}

          {/* Section G — Historical Performance */}
          {history && (
            <Section title="Historical Performance">
              <HistoricalPerformance history={history} />
            </Section>
          )}

          {/* Section H — Execution Readiness */}
          {execution && (
            <Section title="Execution Readiness">
              <ExecutionReadiness execution={execution} />
            </Section>
          )}
        </div>
      )}

      {!loading && !error && !detail && (
        <div style={{ padding: 30, color: "#64748B", fontSize: 12, textAlign: "center" }}>
          Select an opportunity to view details.
        </div>
      )}
    </div>
  );
});

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div
      style={{
        background: "#11151C",
        border: "1px solid #262F3D",
        borderRadius: 10,
        padding: "10px 12px",
      }}
    >
      <div
        style={{
          color: "#F8FAFC",
          fontSize: 10,
          fontWeight: 900,
          textTransform: "uppercase",
          letterSpacing: "0.08em",
          marginBottom: 8,
        }}
      >
        {title}
      </div>
      {children}
    </div>
  );
}

function Row({ label, value, valueColor }: { label: string; value: string; valueColor?: string }) {
  return (
    <div
      style={{
        display: "flex",
        justifyContent: "space-between",
        alignItems: "center",
        padding: "3px 0",
        borderBottom: "1px solid #1E293B",
      }}
    >
      <span style={{ color: "#64748B", fontSize: 10, fontWeight: 700 }}>{label}</span>
      <span style={{ color: valueColor ?? "#E2E8F0", fontSize: 11, fontWeight: 900, fontFamily: "'JetBrains Mono', monospace" }}>
        {value}
      </span>
    </div>
  );
}

export default _OpportunityDrawer;
