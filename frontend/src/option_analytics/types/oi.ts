export interface OIAnalyticsResponse {
  instrument: string;
  expiry: string;
  highestCallOi: number;
  highestCallOiStrike: number;
  highestPutOi: number;
  highestPutOiStrike: number;
  oiConcentration: number;
  support: number;
  resistance: number;
  writing: string;
  unwinding: string;
  freshBuildUp: string;
  strikeRanking: { strike: number; callOi: number; putOi: number; changeCall: number; changePut: number }[];
  updatedAt: string;
}
