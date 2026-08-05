export interface ChainSummaryResponse {
  instrument: string;
  expiry: string;
  spot: number;
  atm: number;
  pcr: number;
  maxPain: number;
  iv: number;
  marketBias: string;
  oiTrend: string;
  gammaBias: string;
  volume: number;
  putCallVolume: number;
  updatedAt: string;
}

export interface IntradayAnalyticsResponse {
  instrument: string;
  expiry: string;
  oiTimeline: { time: string; value: number }[];
  pcrTimeline: { time: string; value: number }[];
  maxPainTimeline: { time: string; value: number }[];
  ivTimeline: { time: string; value: number }[];
  volumeTimeline: { time: string; value: number }[];
  greeksTimeline: { time: string; delta: number; gamma: number; theta: number; vega: number }[];
  updatedAt: string;
}

export interface OptionInsightsResponse {
  instrument: string;
  expiry: string;
  bias: string;
  summary: string;
  expectedMove: string;
  confidence: number;
  factors: string[];
  updatedAt: string;
}
