import { useWidgetData } from "../shared/useWidgetData";
import { getOpportunitySummary, getOpportunities } from "./opportunityApi";
import type { OpportunitySummary, Opportunity } from "./types";

export function useOpportunitySummary() {
  return useWidgetData<OpportunitySummary>(
    getOpportunitySummary,
    "Failed to load opportunity summary",
  );
}

export function useOpportunityList() {
  return useWidgetData<Opportunity[]>(
    getOpportunities,
    "Failed to load opportunities",
  );
}
