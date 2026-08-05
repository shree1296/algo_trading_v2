export type ReplaySpeed = 1 | 2 | 5 | 10 | 100;

export type ReplayStatus = "idle" | "playing" | "paused" | "stopped" | "completed";

export interface ReplayState {
  status: ReplayStatus;
  speed: ReplaySpeed;
  currentTradeIndex: number;
  totalTrades: number;
  currentDate: string;
}

