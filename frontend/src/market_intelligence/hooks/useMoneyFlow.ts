import { usePolling } from "../../dashboard_v2/Hooks/usePolling";
import { getMoneyFlow } from "../services/marketApi";

export function useMoneyFlow() {
  const { data, isLoading, error, refresh } = usePolling(getMoneyFlow, {
    initialLoading: true,
    errorMessage: "Money flow unavailable",
    cacheKey: "market-intelligence:money-flow",
  });

  return {
    moneyFlow: data,
    loading: isLoading,
    error,
    refresh,
  };
}
