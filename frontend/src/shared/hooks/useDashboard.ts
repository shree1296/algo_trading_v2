import { usePolling } from "./usePolling";
import { getDashboardHeader } from "../services/dashboardApi";

export function useDashboard() {
  return usePolling(getDashboardHeader);
}
