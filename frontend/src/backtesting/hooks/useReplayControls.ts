import { useCallback } from "react";
import { useBacktestContext } from "../providers/BacktestProvider";
import type { ReplaySpeed } from "../types/replay";

export function useReplayControls(totalTrades: number) {
  const { replayStatus, replaySpeed, setReplayStatus, setReplaySpeed, selectedTradeNo, setSelectedTradeNo } = useBacktestContext();

  const play = useCallback(() => setReplayStatus("playing"), [setReplayStatus]);
  const pause = useCallback(() => setReplayStatus("paused"), [setReplayStatus]);
  const stop = useCallback(() => { setReplayStatus("stopped"); setSelectedTradeNo(null); }, [setReplayStatus, setSelectedTradeNo]);
  const restart = useCallback(() => { setSelectedTradeNo(null); setReplayStatus("playing"); }, [setSelectedTradeNo, setReplayStatus]);
  const nextTrade = useCallback(() => {
    if (selectedTradeNo !== null && selectedTradeNo < totalTrades - 1) setSelectedTradeNo(selectedTradeNo + 1);
  }, [selectedTradeNo, totalTrades, setSelectedTradeNo]);
  const prevTrade = useCallback(() => {
    if (selectedTradeNo !== null && selectedTradeNo > 0) setSelectedTradeNo(selectedTradeNo - 1);
  }, [selectedTradeNo, setSelectedTradeNo]);
  const changeSpeed = useCallback((speed: ReplaySpeed) => setReplaySpeed(speed), [setReplaySpeed]);
  const goToTrade = useCallback((index: number) => setSelectedTradeNo(index), [setSelectedTradeNo]);

  return { replayStatus, replaySpeed, selectedTradeNo, play, pause, stop, restart, nextTrade, prevTrade, changeSpeed, goToTrade };
}

