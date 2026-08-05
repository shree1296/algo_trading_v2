import { useMemo, useState } from "react";
import { ChevronDown, ChevronRight } from "lucide-react";
import { usePortfolio } from "../Hooks/usePortfolio";
import { useTradingCockpitStream, type ExecutionLogItem, type TradeJourney } from "../Hooks/useTradingCockpitStream";
import type { PortfolioPosition } from "../Types/portfolio";
import {
  WidgetContainer,
  WidgetBody,
  DefaultEmptyState,
} from "../../shared/components/widget";
import {
  COLOR_SUCCESS,
  COLOR_DANGER,
  COLOR_MUTED,
  COLOR_ROW_DIVIDER,
  FONT_MONO,
} from "../../shared/theme/colors";

function formatTime(iso: string): string {
  const d = new Date(iso);
  if (isNaN(d.getTime())) return iso;
  return d.toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false });
}

function formatPrice(v: number | undefined | null): string {
  if (v == null || !isFinite(v)) return "--";
  return v.toLocaleString("en-IN", { maximumFractionDigits: 2 });
}

function mapPositionToTrade(p: PortfolioPosition): TradeJourney {
  const pnl = p.pnl ?? 0;
  const status = p.status === "CLOSED" ? "Closed" : "Running";
  const syntheticStep = (stage: string, statusValue: "PASS" | "RUNNING"): ExecutionLogItem => ({
    id: `${p.symbol}-${stage}`,
    timestamp: p.entryTime,
    symbol: p.symbol,
    stage,
    metric: stage,
    value: "--",
    status: statusValue,
  });

  return {
    id: `portfolio-${p.symbol}-${p.entryTime}`,
    time: formatTime(p.entryTime),
    symbol: p.symbol,
    side: "BUY CE",
    strike: "--",
    entry: formatPrice(p.entryPrice),
    exit: formatPrice(p.currentPrice),
    qty: String(p.quantity ?? "--"),
    pnl: pnl >= 0 ? `+${pnl.toLocaleString("en-IN", { maximumFractionDigits: 2 })}` : `-${Math.abs(pnl).toLocaleString("en-IN", { maximumFractionDigits: 2 })}`,
    pnlPositive: pnl >= 0,
    status,
    latency: "--",
    duration: status === "Running" ? "Live" : "--",
    steps: [
      syntheticStep("Signal Generated", "PASS"),
      syntheticStep("Liquidity PASS", "PASS"),
      syntheticStep("Probability PASS", "PASS"),
      syntheticStep("Brain Score", "PASS"),
      syntheticStep("Adaptive PASS", "PASS"),
      syntheticStep("Risk PASS", "PASS"),
      syntheticStep("Broker", "PASS"),
      syntheticStep(status === "Closed" ? "Exit" : "Position Monitor", status === "Closed" ? "PASS" : "RUNNING"),
    ],
  };
}

function statusColor(status: TradeJourney["status"]): string {
  if (status === "Closed") return "#94A3B8";
  if (status === "Rejected" || status === "Cancelled") return "#EF4444";
  return "#22C55E";
}

export default function RecentTrades() {
  const { positions, loading } = usePortfolio();
  const { trades } = useTradingCockpitStream();
  const [expandedId, setExpandedId] = useState<string | null>(null);

  const rows = useMemo<TradeJourney[]>(() => {
    const portfolioTrades = (positions ?? []).map(mapPositionToTrade);
    const all = [...trades, ...portfolioTrades];
    const seen = new Set<string>();
    return all
      .filter((trade) => {
        const key = `${trade.symbol}-${trade.time}-${trade.status}`;
        if (seen.has(key)) return false;
        seen.add(key);
        return trade.status !== "Running" || trade.steps.some((step) => /FILL|POSITION|ORDER/.test(step.stage.toUpperCase()));
      })
      .slice(0, 50);
  }, [positions, trades]);

  const expanded = rows.find((row) => row.id === expandedId);

  return (
    <WidgetContainer
      title="Recent Executions"
      subtitle="Latest trade history"
      connectionState={loading ? "reconnecting" : "connected"}
    >
      <WidgetBody
        loading={loading && rows.length === 0}
        empty={rows.length === 0}
        emptyState={<DefaultEmptyState message="No completed executions" />}
      >
        <TableHeader />

        <div style={{ flex: 1, minHeight: 0, overflowY: "auto" }}>
          {rows.map((row) => {
            const open = expandedId === row.id;
            return (
              <div key={row.id}>
                <button
                  type="button"
                  onClick={() => setExpandedId(open ? null : row.id)}
                  style={{
                    width: "100%",
                    display: "grid",
                    gridTemplateColumns: "18px 66px 1fr 64px 42px 62px 68px 58px 64px 72px",
                    gap: 7,
                    alignItems: "center",
                    padding: "8px 10px",
                    border: 0,
                    borderBottom: `1px solid ${COLOR_ROW_DIVIDER}`,
                    background: open ? "#0F1B2E" : "#050A14",
                    color: "#E2E8F0",
                    fontFamily: FONT_MONO,
                    fontSize: 10,
                    cursor: "pointer",
                    textAlign: "left",
                  }}
                >
                  {open ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                  <div style={{ color: COLOR_MUTED }}>{row.time}</div>
                  <div style={{ fontWeight: 900 }}>{row.symbol}</div>
                  <div>{row.side}</div>
                  <div>{row.qty}</div>
                  <div>{row.entry}</div>
                  <div style={{ color: statusColor(row.status), fontWeight: 900 }}>{row.status}</div>
                  <div>{row.latency}</div>
                  <div style={{ color: row.pnlPositive === true ? COLOR_SUCCESS : row.pnlPositive === false ? COLOR_DANGER : COLOR_MUTED, fontWeight: 900 }}>{row.pnl ?? "--"}</div>
                  <div>Auto</div>
                  <div style={{ color: row.status === "Rejected" ? "#FCA5A5" : COLOR_MUTED, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                    {row.steps.find((step) => step.status === "FAIL")?.reason ?? "--"}
                  </div>
                </button>
                {open && expanded && <JourneyPanel trade={expanded} />}
              </div>
            );
          })}
        </div>
      </WidgetBody>
    </WidgetContainer>
  );
}

function TableHeader() {
  return (
    <div
      style={{
        flexShrink: 0,
        display: "grid",
        gridTemplateColumns: "18px 66px 1fr 64px 42px 62px 68px 58px 64px 72px",
        gap: 7,
        padding: "7px 10px",
        borderBottom: "1px solid #1E293B",
        background: "#0B1220",
        color: "#94A3B8",
        fontSize: 8,
        fontWeight: 900,
        textTransform: "uppercase",
        letterSpacing: "0.05em",
      }}
    >
      <div />
      <div>Time</div>
      <div>Symbol</div>
      <div>Action</div>
      <div>Qty</div>
      <div>Price</div>
      <div>Status</div>
      <div>Latency</div>
      <div>PnL</div>
      <div>Strategy</div>
      <div>Reason</div>
    </div>
  );
}

function JourneyPanel({ trade }: { trade: TradeJourney }) {
  return (
    <div style={{ background: "#07101D", borderBottom: "1px solid #1E293B", padding: "9px 14px 10px 34px" }}>
      <div style={{ color: "#94A3B8", fontSize: 9, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.1em", marginBottom: 8 }}>
        Trade Journey
      </div>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(5, minmax(0, 1fr))", gap: 6 }}>
        {trade.steps.slice(0, 10).map((step) => (
          <div key={step.id} style={{ border: "1px solid #1E293B", borderRadius: 6, padding: "6px 7px", background: "#050A14" }}>
            <div style={{ color: step.status === "FAIL" ? "#EF4444" : step.status === "RUNNING" ? "#F59E0B" : "#22C55E", fontSize: 9, fontWeight: 900 }}>
              {step.status}
            </div>
            <div style={{ color: "#E2E8F0", fontSize: 10, fontWeight: 800, marginTop: 3, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
              {step.stage}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
