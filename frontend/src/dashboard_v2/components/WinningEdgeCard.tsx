import { useMemo } from "react";
import { useAnalytics } from "../Hooks/useAnalytics";
import {
  WidgetContainer,
  WidgetBody,
} from "../../shared/components/widget";
import {
  COLOR_SUCCESS,
  COLOR_DANGER,
  COLOR_MUTED,
  COLOR_TEXT,
  COLOR_PANEL,
  COLOR_BORDER,
  COLOR_DISABLED,
  SPACING_XS,
  SPACING_MD,
  RADIUS_SM,
  FONT_SIZE_SM,
  FONT_SIZE_MD,
  FONT_SIZE_XL,
} from "../../shared/theme/colors";

export default function WinningEdgeCard() {
  const {
    data: analytics,
    isLoading,
    error,
    refresh,
  } = useAnalytics();

  const netPnL = analytics?.netPnL ?? null;
  const winRate = analytics?.winRate ?? null;
  const winningTrades = analytics?.winningTrades ?? null;
  const avgWin = analytics?.avgWin ?? null;

  const pnlColor = netPnL !== null ? (netPnL >= 0 ? COLOR_SUCCESS : COLOR_DANGER) : COLOR_MUTED;
  const avgWinColor = avgWin !== null ? (avgWin >= 0 ? COLOR_SUCCESS : COLOR_DANGER) : COLOR_SUCCESS;

  const formattedNetPnL = useMemo(() => {
    if (netPnL === null) return "\u2014";
    return `\u20B9${netPnL.toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;
  }, [netPnL]);

  const formattedWinRate = useMemo(() => {
    if (winRate === null) return "\u2014";
    return `${winRate.toFixed(1)}%`;
  }, [winRate]);

  const formattedAvgWin = useMemo(() => {
    if (avgWin === null) return "\u2014";
    return `\u20B9${avgWin.toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;
  }, [avgWin]);

  const isEmpty =
    netPnL === null &&
    winRate === null &&
    winningTrades === null &&
    avgWin === null;

  return (
    <WidgetContainer
      title="Winning Edge"
      subtitle="Trading analytics"
    >
      <WidgetBody
        loading={isLoading}
        error={error ?? undefined}
        onRetry={refresh}
        empty={isEmpty}
      >
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: SPACING_MD }}>
          <MetricBlock label="Net PnL" value={formattedNetPnL} valueColor={pnlColor} loading={isLoading} />
          <MetricBlock label="Win Rate" value={formattedWinRate} valueColor={COLOR_TEXT} loading={isLoading} />
          <MetricBlock label="Winning Trades" value={isLoading ? "\u2014" : winningTrades !== null ? String(winningTrades) : "\u2014"} valueColor={COLOR_TEXT} loading={isLoading} />
          <MetricBlock label="Average Win" value={formattedAvgWin} valueColor={avgWinColor} loading={isLoading} />
        </div>
      </WidgetBody>
    </WidgetContainer>
  );
}

function MetricBlock({
  label,
  value,
  valueColor,
  loading,
}: {
  label: string;
  value: string;
  valueColor: string;
  loading: boolean;
}) {
  return (
    <div style={{
      border: `1px solid ${COLOR_BORDER}`,
      borderRadius: RADIUS_SM,
      background: COLOR_PANEL,
      padding: `${SPACING_XS}px ${SPACING_XS}px`,
    }}>
      <div style={{
        color: COLOR_MUTED,
        textTransform: "uppercase",
        fontWeight: 800,
        letterSpacing: "0.08em",
        fontSize: FONT_SIZE_SM,
        marginBottom: SPACING_XS,
      }}>
        {label}
      </div>
      <div style={{
        color: loading ? COLOR_DISABLED : valueColor,
        fontWeight: 900,
        fontSize: FONT_SIZE_XL,
        lineHeight: 1.1,
      }}>
        {loading ? "\u2014" : value}
      </div>
    </div>
  );
}