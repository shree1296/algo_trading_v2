export interface GreeksPoint {
  strike: number;
  ce_delta: number;
  ce_gamma: number;
  ce_theta: number;
  ce_vega: number;
  ce_rho: number;
  pe_delta: number;
  pe_gamma: number;
  pe_theta: number;
  pe_vega: number;
  pe_rho: number;
}

export interface GreeksResponse {
  instrument: string;
  expiry: string;
  greeks: GreeksPoint[];
  updatedAt: string;
}
