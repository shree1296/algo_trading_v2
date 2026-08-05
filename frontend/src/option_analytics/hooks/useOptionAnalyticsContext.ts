import { useContext } from "react";
import { OptionAnalyticsContext, type OptionAnalyticsContextValue } from "../providers/OptionAnalyticsProvider";

export function useOptionAnalyticsContext(): OptionAnalyticsContextValue {
  const ctx = useContext(OptionAnalyticsContext);
  if (!ctx) {
    throw new Error("useOptionAnalyticsContext must be used within OptionAnalyticsProvider");
  }
  return ctx;
}
