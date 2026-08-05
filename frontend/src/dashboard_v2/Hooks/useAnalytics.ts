import { usePolling } from "./usePolling";
import { getDashboardAnalytics } from "../Services/dashboardApi";

export function useAnalytics() {
  return usePolling(getDashboardAnalytics, {
    initialLoading: false,
    errorMessage: "Failed to load analytics",
  });
}

