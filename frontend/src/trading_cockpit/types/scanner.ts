/** Scanner candidate types for the Live Scanner Leaderboard */

export interface ScannerCandidate {
  /** Canonical unique instrument identifier */
  instrumentId: string;
  /** Rank on the leaderboard */
  rank: number;
  /** Symbol e.g. BANKNIFTY */
  symbol: string;
  /** Asset type e.g. CE, PE */
  assetType: string;
  /** Scanner strategy name */
  strategy: string;
  /** Scanner score (0-100) */
  score: number;
  /** Win probability (0-100) */
  probability: number;
  /** AI confidence (0-100) */
  confidence: number;
  /** Liquidity score */
  liquidity: string;
  /** Suggested action */
  action: string;
  /** Strike price */
  strike: string;
  /** Whether the candidate is new */
  isNew: boolean;
  /** Last traded price (from MarketCache via WebSocket payload) */
  ltp: string;
  /** Open interest (from MarketCache via WebSocket payload) */
  oi: string;
  /** Market trend direction (from FeatureEngine via WebSocket payload) */
  trend: string;
  /** Human-readable strength label (from ScannerEnhancer) */
  strength: string;
}

/** Opportunity queue item */
export interface OpportunityItem {
  /** Symbol */
  symbol: string;
  /** Asset type */
  type: string;
  /** Win probability */
  probability: number;
  /** When the opportunity was created */
  time: string;
  /** Countdown in seconds */
  countdown: number;
  /** Current state */
  state: 'WAITING' | 'RISK_REVIEW' | 'READY' | 'EXECUTING' | 'MONITORING' | 'EXPIRED';
  /** Reason for current state */
  reason: string;
}
