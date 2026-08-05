import { memo, useCallback, useMemo, useRef, useEffect } from "react";
import type { Opportunity, OpportunityFilters } from "../../types/opportunity";
import { useOpportunities } from "../../hooks/useOpportunities";

interface Props {
  filters: OpportunityFilters;
  selectedId: string | null;
  onSelect: (id: string | null) => void;
}

function matchesSearch(o: Opportunity, search: string): boolean {
  if (!search) return true;
  const s = search.toLowerCase();
  return o.symbol.toLowerCase().includes(s) || o.strategy.toLowerCase().includes(s) || o.instrument.toLowerCase().includes(s);
}

function matchesFilters(o: Opportunity, f: OpportunityFilters): boolean {
  if (f.instrument.length > 0 && !f.instrument.includes(o.instrument)) return false;
  if (f.confidence !== "All") {
    const threshold = Number(f.confidence.replace("+", ""));
    if (o.confidence < threshold) return false;
  }
  if (f.expectedValue !== "All") {
    if (f.expectedValue === "Positive" && o.expectedValue <= 0) return false;
    const threshold = Number(f.expectedValue.replace(">", ""));
    if (!isNaN(threshold) && o.expectedValue <= threshold) return false;
  }
  if (f.strategy.length > 0 && !f.strategy.includes(o.strategy)) return false;
  if (f.direction.length > 0 && !f.direction.includes(o.direction)) return false;
  return true;
}

const ACTION_COLORS: Record<string, string> = {
  BUY: "#22C55E",
  SELL: "#EF4444",
  WATCH: "#F59E0B",
  PASS: "#64748B",
};

const RISK_COLORS: Record<string, string> = {
  LOW: "#22C55E",
  MEDIUM: "#F59E0B",
  HIGH: "#EF4444",
};

function fmtPct(v: number): string {
  return `${v.toFixed(v % 1 === 0 ? 0 : 1)}%`;
}

function fmtDec(v: number): string {
  return v.toFixed(1);
}

function pctColor(v: number): string {
  if (v >= 90) return "#22C55E";
  if (v >= 80) return "#3B82F6";
  if (v >= 70) return "#F59E0B";
  return "#EF4444";
}

const _OpportunityTable = memo(function OpportunityTable({ filters, selectedId, onSelect }: Props) {
  const { opportunities, loading } = useOpportunities();
  const selectedRef = useRef<HTMLDivElement | null>(null);

  const filtered = useMemo(() => {
    return opportunities.filter((o) => matchesFilters(o, filters) && matchesSearch(o, filters.search));
  }, [opportunities, filters]);

  // Auto-scroll to selected row
  useEffect(() => {
    if (selectedRef.current) {
      selectedRef.current.scrollIntoView({ block: "nearest", behavior: "smooth" });
    }
  }, [selectedId]);

  const handleRowClick = useCallback(
    (id: string) => {
      onSelect(selectedId === id ? null : id);
    },
    [selectedId, onSelect]
  );

  if (loading && opportunities.length === 0) {
    return (
      <div style={{ color: "#64748B", fontSize: 12, fontWeight: 700, textAlign: "center", padding: 40 }}>
        Loading opportunities...
      </div>
    );
  }

  if (filtered.length === 0) {
    return (
      <div style={{ color: "#64748B", fontSize: 12, fontWeight: 700, textAlign: "center", padding: 40 }}>
        No opportunities match the current filters.
      </div>
    );
  }

  const headerStyle: React.CSSProperties = {
    position: "sticky",
    top: 0,
    zIndex: 2,
    background: "#0B1220",
    borderBottom: "1px solid #262F3D",
    padding: "8px 6px",
    color: "#64748B",
    fontSize: 9,
    fontWeight: 900,
    textTransform: "uppercase",
    letterSpacing: "0.08em",
    whiteSpace: "nowrap",
  };

  return (
    <div
      style={{
        background: "#11151C",
        border: "1px solid #262F3D",
        borderRadius: 12,
        overflow: "hidden",
        display: "flex",
        flexDirection: "column",
        height: "100%",
      }}
    >
      {/* Header row */}
      <div style={{ display: "grid", gridTemplateColumns: "32px 80px 72px 64px 80px 72px 72px 68px 68px 56px 64px 64px 60px", ...headerStyle }}>
        <div>#</div>
        <div>Symbol</div>
        <div>Instrument</div>
        <div>Direction</div>
        <div>Strategy</div>
        <div>Prob</div>
        <div>Conf</div>
        <div>EV</div>
        <div>Brain</div>
        <div>Risk</div>
        <div>Liq</div>
        <div>R/R</div>
        <div>Action</div>
      </div>

      {/* Rows */}
      <div style={{ flex: 1, overflowY: "auto" }}>
        {filtered.map((o) => {
          const isSelected = selectedId === o.id;
          return (
            <div
              key={o.id}
              ref={isSelected ? selectedRef : undefined}
              onClick={() => handleRowClick(o.id)}
              style={{
                display: "grid",
                gridTemplateColumns: "32px 80px 72px 64px 80px 72px 72px 68px 68px 56px 64px 64px 60px",
                padding: "6px 6px",
                borderBottom: "1px solid #1E293B",
                background: isSelected ? "#1E293B" : "transparent",
                cursor: "pointer",
                fontSize: 11,
                fontWeight: 700,
                fontFamily: "'JetBrains Mono', 'Consolas', monospace",
                color: "#E2E8F0",
                alignItems: "center",
                transition: "background 0.1s",
              }}
              onMouseEnter={(e) => { if (!isSelected) e.currentTarget.style.background = "#1A1F2E"; }}
              onMouseLeave={(e) => { if (!isSelected) e.currentTarget.style.background = "transparent"; }}
            >
              <div style={{ color: "#64748B" }}>{o.rank}</div>
              <div style={{ display: "flex", alignItems: "center", gap: 4 }}>
                {o.badge && (
                  <span
                    style={{
                      fontSize: 7,
                      fontWeight: 900,
                      padding: "1px 3px",
                      borderRadius: 3,
                      background: o.badge === "NEW" ? "#22C55E33" : o.badge === "IMPROVING" ? "#3B82F633" : o.badge === "EXECUTING" ? "#F59E0B33" : "#EF444433",
                      color: o.badge === "NEW" ? "#22C55E" : o.badge === "IMPROVING" ? "#3B82F6" : o.badge === "EXECUTING" ? "#F59E0B" : "#EF4444",
                    }}
                  >
                    {o.badge}
                  </span>
                )}
                {o.symbol}
              </div>
              <div>{o.instrument}</div>
              <div style={{ color: o.direction === "Bullish" ? "#22C55E" : o.direction === "Bearish" ? "#EF4444" : "#94A3B8" }}>
                {o.direction}
              </div>
              <div style={{ color: "#94A3B8", fontSize: 10 }}>{o.strategy}</div>
              <div style={{ color: pctColor(o.probability) }}>{fmtPct(o.probability)}</div>
              <div style={{ color: pctColor(o.confidence) }}>{fmtPct(o.confidence)}</div>
              <div style={{ color: o.expectedValue >= 8 ? "#22C55E" : o.expectedValue >= 5 ? "#3B82F6" : o.expectedValue > 0 ? "#F59E0B" : "#EF4444" }}>
                {fmtDec(o.expectedValue)}
              </div>
              <div style={{ color: pctColor(o.brainScore) }}>{fmtPct(o.brainScore)}</div>
              <div style={{ color: RISK_COLORS[o.risk] }}>{o.risk}</div>
              <div>{fmtDec(o.liquidity)}</div>
              <div style={{ color: o.rewardRisk >= 3 ? "#22C55E" : o.rewardRisk >= 2 ? "#F59E0B" : "#EF4444" }}>
                {fmtDec(o.rewardRisk)}
              </div>
              <div
                style={{
                  color: ACTION_COLORS[o.action] ?? "#94A3B8",
                  fontWeight: 900,
                }}
              >
                {o.action}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
});

export default _OpportunityTable;
