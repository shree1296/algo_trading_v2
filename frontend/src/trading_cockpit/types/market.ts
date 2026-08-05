/** Market summary types for the Trading Cockpit KPI Bar */

export interface MarketSummary {
  /** NIFTY 50 spot price */
  nifty: number | null;
  /** BANKNIFTY spot price */
  banknifty: number | null;
  /** Put-Call Ratio */
  pcr: number | null;
  /** Max Pain strike */
  maxPain: number | null;
  /** Market regime (e.g. TRENDING, RANGING, VOLATILE) */
  regime: string;
  /** AI confidence percentage */
  aiConfidence: number | null;
  /** Pipeline latency in ms */
  latencyMs: number | null;
  /** Market status (LIVE, CLOSED, etc.) */
  marketStatus: string;
  /** Feed status */
  feedStatus: string;
}
