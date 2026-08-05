/**
 * Analytics payload from GET /api/v1/dashboard/analytics.
 *
 * Trading-performance metrics are nullable: `null` means "data does not
 * exist yet" (owned by the portfolio/execution subsystem). The frontend
 * must NEVER render `null` as a production value — it renders `--` and
 * surfaces the `availability` metadata instead.
 */
export interface AnalyticsPayload {
    netPnL: number | null;
    winRate: number | null;
    winningTrades?: number | null;
    avgWin: number | null;
    avgLoss: number | null;
    riskReward?: number | null;
    sharpe: number | null;
    drawdown: number | null;
    equityCurve: number[] | null;

    /** Layer 3 option-chain analytics per symbol (real data when available). */
    analytics?: Record<string, unknown>;

    /**
     * Per-field availability metadata: { status, reason, owner }.
     * Present when a metric is unavailable so the UI can explain why.
     */
    availability?: Record<string, {
        status: string;
        reason?: string;
        owner?: string;
        resolution?: string;
    }>;
}
