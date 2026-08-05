/**
 * ===============================================================
 * Portfolio Types
 * Layer 15 - Dashboard V2
 * ===============================================================
 *
 * Shared interfaces used by:
 *
 * • Portfolio.tsx
 * • usePortfolio.ts
 * • portfolioApi.ts
 *
 * Mirrors backend Layer 8 / Layer 10 portfolio information.
 *
 * ===============================================================
 */

export type PositionSide = "LONG" | "SHORT";

export type PositionStatus =
  | "OPEN"
  | "CLOSED"
  | "PARTIAL";

export interface PortfolioPosition {

  symbol: string;

  strategy: string;

  side: PositionSide;

  quantity: number;

  entryPrice: number;

  currentPrice: number;

  pnl: number;

  pnlPercent: number;

  status: PositionStatus;

  entryTime: string;

  stopLoss?: number;

  target?: number;

  confidence?: number;

  probability?: number;
}

export interface PortfolioSummary {

  equity: number;

  cash: number;

  dailyPnl: number;

  totalPnl: number;

  realizedPnl: number | null;

  unrealizedPnl: number | null;

  exposure: number;

  exposurePercent: number;

  riskUtilization: number;

  openPositions: number;

  closedPositions: number;

  winningTrades: number;

  losingTrades: number;
}

export interface PortfolioResponse {

  summary: PortfolioSummary;

  positions: PortfolioPosition[];

  timestamp: string;
}

export interface PortfolioCard {

  title: string;

  value: string | number;

  color?: string;

  change?: number;

  suffix?: string;
}