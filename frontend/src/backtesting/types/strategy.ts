export interface Strategy {
  id: string;
  name: string;
  scanner: string;
  version: string;
  description: string;
  created: string;
  status: string;
}

export interface BacktestStrategiesResponse {
  strategies: Strategy[];
}

