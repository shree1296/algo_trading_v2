/** An opportunity row returned by the backend (pre-ranked) */
export interface Opportunity {
  rank: number;
  id: string;
  symbol: string;
  instrument: string;
  direction: 'Bullish' | 'Bearish' | 'Neutral';
  strategy: string;
  probability: number;
  confidence: number;
  expectedValue: number;
  brainScore: number;
  risk: 'LOW' | 'MEDIUM' | 'HIGH';
  liquidity: number;
  rewardRisk: number;
  action: 'BUY' | 'SELL' | 'WATCH' | 'PASS';
  expiry: string;
  currentPrice: number;
  entry: number;
  stopLoss: number;
  target1: number;
  target2: number;
  target3: number;
  badge?: 'NEW' | 'IMPROVING' | 'EXECUTING' | 'EXPIRED';
  lastEvaluated: string;
  pinned?: boolean;
}

/** Summary of the opportunity universe */
export interface OpportunitySummary {
  totalOpportunities: number;
  tradable: number;
  watchlist: number;
  averageConfidence: number;
  averageEV: number;
  marketBias: string;
  activeStrategies: string[];
}

/** Detail for a single opportunity (drawer) */
export interface OpportunityDetail {
  id: string;
  summary: {
    symbol: string;
    instrument: string;
    expiry: string;
    currentPrice: number;
    direction: string;
    strategy: string;
    rank: number;
    recommendation: string;
    confidence: number;
    expectedValue: number;
  };
  aiExplanation: {
    marketRegime: string;
    supportingFactors: string[];
    pattern: string;
    flow: string;
    gamma: string;
    oiShift: string;
    momentum: string;
    volume: string;
    pcr: string;
    liquidity: string;
    confidence: number;
  };
  risk: {
    entry: number;
    stopLoss: number;
    target1: number;
    target2: number;
    target3: number;
    risk: number;
    reward: number;
    rewardRisk: number;
    kellyPercent: number;
    suggestedCapital: number;
    holdingTime: string;
  };
  technical: {
    currentTrend: string;
    vwap: number;
    emaAlignment: string;
    rsi: number;
    atr: number;
    ivRank: number;
    pcr: number;
    maxPain: number;
    oiConcentration: number;
  };
  supportingSignals: {
    scannerAgreement: number;
    brainScore: number;
    probability: number;
    featureCount: number;
    patternMatch: string;
    confidenceDrivers: { driver: string; value: string }[];
  };
  contradictingSignals: {
    highIv: boolean;
    weakBreadth: boolean;
    resistance: boolean;
    lowLiquidity: boolean;
    negativeDivergence: boolean;
    explanation: string;
  };
  history: {
    pastSimilarSetups: number;
    winRate: number;
    averageWin: number;
    averageLoss: number;
    maxDrawdown: number;
    profitFactor: number;
    sharpe: number;
    numberOfTrades: number;
  };
  execution: {
    brokerReady: boolean;
    riskApproved: boolean;
    marginAvailable: boolean;
    orderType: string;
    positionSize: number;
    executionStatus: string;
  };
}

/** Filter state */
export interface OpportunityFilters {
  instrument: string[];
  confidence: string;
  expectedValue: string;
  strategy: string[];
  direction: string[];
  marketRegime: string[];
  search: string;
}
