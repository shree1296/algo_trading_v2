import { useAnalytics } from "../Hooks/useAnalytics";
import { Theme } from "../Theme/theme";

export default function WinningEdge() {
  const { data, isLoading } = useAnalytics();

  return (
    <section
      className={Theme.card}
      style={{
        minHeight: 320,
        height: 320,
        display: "flex",
        flexDirection: "column",
      }}
    >
      {/* Header */}
      <header className={Theme.cardHeader}>
        <h3 className={Theme.cardTitle}>Winning Edge</h3>

        <div className={Theme.badgeGreen}>EDGE ACTIVE</div>
      </header>

      {/* Body */}
      <div
        className="flex flex-col flex-1"
        style={{
          minHeight: 0,
        }}
      >
        {/* KPI Grid */}
        <div className="mt-2 grid grid-cols-2 gap-4">
          <div>
            <div className={Theme.metricLabel}>Net PnL</div>

            <div className={Theme.metricValuePos}>
              {isLoading || !data || data.netPnL == null ? "—" : data.netPnL.toFixed(2)}
            </div>
          </div>

          <div>
            <div className={Theme.metricLabel}>Win Rate</div>

            <div className={Theme.metricValue}>
              {isLoading || !data || data.winRate == null
                ? "—"
                : `${data.winRate.toFixed(1)}%`}
            </div>
          </div>

          <div>
            <div className={Theme.metricLabel}>Winning Trades</div>

            <div className={Theme.metricValuePos}>
              {isLoading || !data || data.winningTrades == null ? "—" : String(data.winningTrades)}
            </div>
          </div>

          <div>
            <div className={Theme.metricLabel}>Average Win</div>

            <div className={Theme.metricValuePos}>
              {isLoading || !data || data.avgWin == null ? "—" : data.avgWin.toFixed(2)}
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
