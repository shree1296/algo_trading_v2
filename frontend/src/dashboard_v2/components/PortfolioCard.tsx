import { useMemo } from "react";
import { usePortfolio } from "../Hooks/usePortfolio";
import {
  WidgetContainer,
  WidgetBody,
} from "../../shared/components/widget";
import {
  COLOR_SUCCESS,
  COLOR_DANGER,
  COLOR_MUTED,
  COLOR_TEXT,
  COLOR_TEXT_PRIMARY,
  COLOR_PANEL,
  COLOR_BORDER,
  COLOR_ROW_DIVIDER,
  COLOR_DISABLED,
  SPACING_XS,
  SPACING_SM,
  SPACING_MD,
  SPACING_LG,
  RADIUS_SM,
  RADIUS_MD,
  FONT_SIZE_XS,
  FONT_SIZE_MD,
  FONT_MONO,
} from "../../shared/theme/colors";

function money(value: number | null | undefined): string {
  if (value == null || !isFinite(value)) return "--";
  return `Rs ${value.toLocaleString("en-IN", { maximumFractionDigits: 0 })}`;
}

function pct(value: number | null | undefined): string {
  if (value == null || !isFinite(value)) return "--";
  return `${value.toFixed(1)}%`;
}

export default function PortfolioCard() {
  const {
    summary,
    positions,
    loading,
    error,
    refresh,
    lastUpdated,
    hasPositions,
  } = usePortfolio();

  const mtm = useMemo(() => positions.reduce((sum, p) => sum + (p.pnl ?? 0), 0), [positions]);
  const exposure = summary?.exposure ?? null;
  const riskUsed = summary?.riskUtilization ?? null;
  const open = positions.filter((p) => p.status === "OPEN");
  const currentSize = open.reduce((sum, p) => sum + p.quantity, 0);
  const connectionState = error && !loading ? "disconnected" : "connected";

  return (
    <WidgetContainer
      title="Portfolio"
      subtitle="Live positions"
      lastUpdated={lastUpdated ? new Date(lastUpdated).getTime() : undefined}
      connectionState={connectionState}
    >
      <WidgetBody
          loading={loading}
          empty={!hasPositions}
          error={error ?? undefined}
          onRetry={refresh}
        >
          {/* ── Metrics Grid ── */}
          <div style={{ flexShrink: 0, display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: SPACING_XS, marginBottom: SPACING_MD }}>
            <Metric label="Equity" value={money(summary?.equity)} loading={loading} />
            <Metric label="Cash" value={money(summary?.cash)} loading={loading} />
            <Metric label="Margin Used" value={money(summary?.exposure)} loading={loading} />
            <Metric label="Avail Margin" value={money(summary?.cash)} loading={loading} />
            <Metric label="Open Pos" value={String(summary?.openPositions ?? open.length)} loading={loading} />
            <Metric label="Exposure" value={money(exposure)} loading={loading} />
            <Metric label="Today PnL" value={money(summary?.dailyPnl)} color={(summary?.dailyPnl ?? 0) >= 0 ? COLOR_SUCCESS : COLOR_DANGER} loading={loading} />
            <Metric label="MTM" value={money(mtm)} color={mtm >= 0 ? COLOR_SUCCESS : COLOR_DANGER} loading={loading} />
            <Metric label="Daily DD" value="--" loading={loading} />
            <Metric label="Max Loss" value="--" loading={loading} />
            <Metric label="Utilization" value={pct(riskUsed)} color={(riskUsed ?? 0) > 80 ? COLOR_DANGER : COLOR_TEXT} loading={loading} />
            <Metric label="Pos Size" value={String(currentSize)} loading={loading} />
          </div>

          {/* ── Positions Table ── */}
          <div style={{ flex: 1, minHeight: 0, border: `1px solid ${COLOR_BORDER}`, borderRadius: RADIUS_MD, overflow: "hidden" }}>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 42px 58px 58px", gap: SPACING_XS, padding: `${SPACING_XS}px ${SPACING_SM}px`, background: COLOR_ROW_DIVIDER, color: COLOR_MUTED, fontSize: FONT_SIZE_XS, fontWeight: 900, textTransform: "uppercase" }}>
              <div>Symbol</div>
              <div>Qty</div>
              <div>MTM</div>
              <div>Status</div>
            </div>
            <div style={{ maxHeight: "100%", overflowY: "auto" }}>
              {open.length === 0 ? (
                <div style={{ color: COLOR_DISABLED, fontSize: FONT_SIZE_MD, fontWeight: 800, textAlign: "center", padding: SPACING_LG }}>
                  No open positions
                </div>
              ) : (
                open.slice(0, 4).map((p) => (
                  <div key={`${p.symbol}-${p.entryTime}`} style={{ display: "grid", gridTemplateColumns: "1fr 42px 58px 58px", gap: SPACING_XS, padding: `${SPACING_XS}px ${SPACING_SM}px`, borderTop: `1px solid ${COLOR_ROW_DIVIDER}`, color: COLOR_TEXT_PRIMARY, fontSize: FONT_SIZE_MD, fontFamily: FONT_MONO }}>
                    <div style={{ fontWeight: 900, overflow: "hidden", textOverflow: "ellipsis" }}>{p.symbol}</div>
                    <div>{p.quantity}</div>
                    <div style={{ color: p.pnl >= 0 ? COLOR_SUCCESS : COLOR_DANGER }}>{money(p.pnl)}</div>
                    <div>{p.status}</div>
                  </div>
                ))
              )}
            </div>
          </div>
        </WidgetBody>
    </WidgetContainer>
  );
}

function Metric({ label, value, color = COLOR_TEXT, loading }: { label: string; value: string; color?: string; loading: boolean }) {
  return (
    <div style={{ minWidth: 0, border: `1px solid ${COLOR_BORDER}`, borderRadius: RADIUS_SM, background: COLOR_PANEL, padding: `${SPACING_XS}px ${SPACING_XS}px` }}>
      <div style={{ color: COLOR_MUTED, textTransform: "uppercase", fontWeight: 900, letterSpacing: "0.04em", fontSize: FONT_SIZE_XS, whiteSpace: "nowrap" }}>
        {label}
      </div>
      <div style={{ color: loading ? COLOR_DISABLED : color, fontWeight: 900, fontSize: FONT_SIZE_MD, lineHeight: 1.15, marginTop: SPACING_XS, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
        {loading ? "--" : value}
      </div>
    </div>
  );
}