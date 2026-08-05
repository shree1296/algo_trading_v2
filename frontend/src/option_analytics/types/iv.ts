export interface IVPoint {
  strike: number;
  ce_iv: number;
  pe_iv: number;
  atmIv: number;
  skew: number;
}

export interface IVSmileResponse {
  instrument: string;
  expiry: string;
  currentIv: IVPoint[];
  previousIv: IVPoint[];
  atmIv: number;
  skew: number;
  smile: number;
  termStructure: { expiry: string; atmIv: number }[];
  updatedAt: string;
}
