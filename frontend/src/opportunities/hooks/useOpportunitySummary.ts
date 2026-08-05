import { usePolling } from "../../dashboard_v2/Hooks/usePolling";
import { getOpportunitySummary } from "../services/opportunityApi";

export function useOpportunitySummary() {
  const { data, isLoading, error, refresh } = usePolling(getOpportunitySummary, {
    initialLoading: true,
    errorMessage: "Opportunity summary unavailable",
  });

  return {
    summary: data,
    loading: isLoading,
    error,
    refresh,
  };
}
