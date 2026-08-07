import { useWidgetData } from "../shared/useWidgetData";
import { getPortfolioCapital, getDashboardHeader } from "./capitalApi";
import type { PortfolioCapital, DashboardHeaderInfo } from "./types";

export function usePortfolioCapital() {
  return useWidgetData<PortfolioCapital>(
    getPortfolioCapital,
    "Failed to load portfolio capital",
  );
}

export function useDashboardHeader() {
  return useWidgetData<DashboardHeaderInfo>(
    getDashboardHeader,
    "Failed to load dashboard header",
  );
}
