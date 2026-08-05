import { useState, useEffect } from "react";
import { getBacktestConfiguration } from "../services/backtestApi";
import type { BacktestConfigurationResponse } from "../types/backtest";

const DEFAULT: BacktestConfigurationResponse = {
  instruments: [], timeframes: [], defaultCapital: 1000000,
  defaultCommission: 0.0003, defaultSlippage: 0.001, defaultRiskPercent: 1.0, maxPositions: 5,
};

export function useBacktestConfiguration() {
  const [data, setData] = useState<BacktestConfigurationResponse>(DEFAULT);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;
    getBacktestConfiguration()
      .then((r) => { if (mounted) { setData(r); setError(null); } })
      .catch((e) => { if (mounted) setError(e instanceof Error ? e.message : String(e)); })
      .finally(() => { if (mounted) setLoading(false); });
    return () => { mounted = false; };
  }, []);

  return { data, loading, error };
}

