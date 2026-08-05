export interface ChainRow {
  strike: number;
  isAtm: boolean;
  isItm: boolean;
  isOtm: boolean;

  // CALL side
  ce_oi: number;
  ce_oi_change: number;
  ce_volume: number;
  ce_iv: number;
  ce_delta: number;
  ce_gamma: number;
  ce_theta: number;
  ce_vega: number;
  ce_ltp: number;
  ce_bid: number;
  ce_ask: number;

  // PUT side
  pe_oi: number;
  pe_oi_change: number;
  pe_volume: number;
  pe_iv: number;
  pe_delta: number;
  pe_gamma: number;
  pe_theta: number;
  pe_vega: number;
  pe_ltp: number;
  pe_bid: number;
  pe_ask: number;
}

export interface OptionChainResponse {
  instrument: string;
  expiry: string;
  spot: number;
  atm: number;
  chain: ChainRow[];
  updatedAt: string;
}
