/** Portfolio summary types for the Trading Cockpit */

export interface PortfolioSummary {
  /** Available capital */
  availableCapital: number | null;
  /** Used capital */
  usedCapital: number | null;
  /** Today's P&L */
  todayPnl: number | null;
  /** Number of open positions */
  openPositions: number;
  /** Number of closed positions */
  closedPositions: number;
  /** Winning percentage */
  winningPercent: number | null;
  /** Daily drawdown percentage */
  dailyDrawdown: number | null;
  /** Risk utilization percentage */
  riskUtilization: number | null;
}

export interface RecentExecution {
  /** Execution timestamp */
  time: string;
  /** Symbol */
  symbol: string;
  /** Action (BUY/SELL) */
  action: string;
  /** Quantity */
  qty: number;
  /** Entry price */
  entry: number | null;
  /** Exit price */
  exit: number | null;
  /** P&L amount */
  pnl: number | null;
  /** Status */
  status: string;
}
