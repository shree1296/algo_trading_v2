import { usePolling } from "../../dashboard_v2/Hooks/usePolling";
import { getOpportunities } from "../services/opportunityApi";

export function useOpportunities() {
  const { data, isLoading, error, refresh } = usePolling(getOpportunities, {
    initialLoading: true,
    errorMessage: "Opportunities unavailable",
  });

  return {
    opportunities: data ?? [],
    loading: isLoading,
    error,
    refresh,
  };
}
