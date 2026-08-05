import { usePolling } from "./usePolling";
import { getDashboardHeader } from "../Services/dashboardApi";

export function useDashboard() {
  return usePolling(getDashboardHeader);
}

