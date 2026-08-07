import { useWidgetData } from "../shared/useWidgetData";
import { getMarketRegime, getCurrentDecision } from "./tradingObjectiveApi";
import type { MarketRegime, CurrentDecision } from "./types";

export function useMarketRegime() {
  return useWidgetData<MarketRegime>(getMarketRegime, "Failed to load market regime");
}

export function useCurrentDecision() {
  return useWidgetData<CurrentDecision>(
    getCurrentDecision,
    "Failed to load current decision",
  );
}
