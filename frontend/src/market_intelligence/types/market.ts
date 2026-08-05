/** Market Summary — KPI strip data */
export interface MarketSummary {
  nifty: number | null;
  banknifty: number | null;
  vix: number | null;
  advanceDecline: { advancers: number; decliners: number; ratio: number } | null;
  marketRegime: string;
  moneyFlow: number | null;
  overallStrength: number | null;
  marketSentiment: string;
  timestamp: string;
}

/** Market Breadth data */
export interface MarketBreadth {
  advancers: number;
  decliners: number;
  advanceDeclineRatio: number;
  newHighs52w: number;
  newLows52w: number;
  above20Ema: number;
  above50Ema: number;
  above200Ema: number;
  gapUp: number;
  gapDown: number;
  averageVolume: number;
  breadthScore: number;
  timestamp: string;
}

/** Regime Summary */
export interface MarketRegime {
  regime: 'Trending' | 'Range' | 'Volatile' | 'Low Volatility' | 'Breakout' | 'Distribution' | 'Accumulation' | 'Expansion' | 'Compression';
  confidence: number;
  duration: string;
  supportingEvidence: string[];
  timestamp: string;
}

/** Sector Rotation item */
export interface SectorRotationItem {
  rank: number;
  sector: string;
  todayReturn: number;
  weeklyReturn: number;
  relativeStrength: number;
  momentum: number;
  moneyFlow: number;
  leader: string;
  status: 'Strong' | 'Improving' | 'Neutral' | 'Weakening';
}

/** Money Flow data */
export interface MoneyFlow {
  institutionalFlow: number;
  retailFlow: number;
  sectorFlow: { sector: string; flow: number }[];
  fii: number;
  dii: number;
  netBuyers: number;
  netSellers: number;
  volumeSurge: number;
  capitalRotation: number;
  timestamp: string;
}

/** Relative Strength item */
export interface RelativeStrengthItem {
  rank: number;
  industry: string;
  strength: number;
  momentum: number;
  volume: number;
  trend: 'Up' | 'Down' | 'Sideways';
  leadership: number;
  score: number;
}

/** Industry Ranking item */
export interface IndustryRankingItem {
  industry: string;
  marketCap: number;
  dailyPercent: number;
  weeklyPercent: number;
  monthlyPercent: number;
  rs: number;
  momentum: number;
  breadth: number;
  moneyFlow: number;
  trend: 'Up' | 'Down' | 'Sideways';
  rating: 'A' | 'B' | 'C' | 'D' | 'E';
}

/** Heatmap item */
export interface HeatmapItem {
  symbol: string;
  sector: string;
  marketCap: number;
  dailyChange: number;
  volume: number;
  color: string;
}

/** Market Leaders */
export interface MarketLeaders {
  highs52w: { symbol: string; price: number; volume: number }[];
  lows52w: { symbol: string; price: number; volume: number }[];
  intradayHighs: { symbol: string; price: number; change: number }[];
  intradayLows: { symbol: string; price: number; change: number }[];
  strongBreakouts: { symbol: string; price: number; volume: number }[];
  weakBreakdowns: { symbol: string; price: number; volume: number }[];
  timestamp: string;
}

/** Market Commentary */
export interface MarketCommentary {
  regime: string;
  summary: string;
  sectorHighlights: { sector: string; note: string }[];
  moneyFlowNote: string;
  breadthNote: string;
  outlook: string;
  timestamp: string;
}
