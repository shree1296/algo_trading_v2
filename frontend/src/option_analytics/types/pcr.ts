export interface PCRMaxPainResponse {
  instrument: string;
  expiry: string;
  pcr: number;
  pcrTrend: string;
  pcrChange: number;
  pcrSignal: string;
  maxPain: number;
  maxPainPrevious: number;
  maxPainDistance: number;
  maxPainMovement: string;
  bias: string;
  interpretation: string;
  timeline: { time: string; pcr: number; maxPain: number }[];
  updatedAt: string;
}
