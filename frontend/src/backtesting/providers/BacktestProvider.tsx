import { createContext, useContext, useState, useCallback, useMemo, type ReactNode } from "react";

export interface BacktestContextValue {
  runId: string | null;
  selectedTradeNo: number | null;
  replayStatus: "idle" | "playing" | "paused" | "stopped" | "completed";
  replaySpeed: number;
  setRunId: (id: string | null) => void;
  setSelectedTradeNo: (no: number | null) => void;
  setReplayStatus: (s: "idle" | "playing" | "paused" | "stopped" | "completed") => void;
  setReplaySpeed: (s: number) => void;
}

const BacktestContext = createContext<BacktestContextValue | null>(null);

export function BacktestProvider({ children }: { children: ReactNode }) {
  const [runId, setRunId] = useState<string | null>(null);
  const [selectedTradeNo, setSelectedTradeNo] = useState<number | null>(null);
  const [replayStatus, setReplayStatus] = useState<"idle" | "playing" | "paused" | "stopped" | "completed">("idle");
  const [replaySpeed, setReplaySpeed] = useState(1);

  const value = useMemo<BacktestContextValue>(
    () => ({ runId, selectedTradeNo, replayStatus, replaySpeed, setRunId, setSelectedTradeNo, setReplayStatus, setReplaySpeed }),
    [runId, selectedTradeNo, replayStatus, replaySpeed],
  );

  return <BacktestContext.Provider value={value}>{children}</BacktestContext.Provider>;
}

export function useBacktestContext(): BacktestContextValue {
  const ctx = useContext(BacktestContext);
  if (!ctx) throw new Error("useBacktestContext must be used within BacktestProvider");
  return ctx;
}

