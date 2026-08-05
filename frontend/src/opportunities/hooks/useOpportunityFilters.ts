import { useState, useCallback } from "react";
import type { OpportunityFilters } from "../types/opportunity";

const defaultFilters: OpportunityFilters = {
  instrument: [],
  confidence: "All",
  expectedValue: "All",
  strategy: [],
  direction: [],
  marketRegime: [],
  search: "",
};

export function useOpportunityFilters() {
  const [filters, setFilters] = useState<OpportunityFilters>(defaultFilters);

  const setFilter = useCallback(<K extends keyof OpportunityFilters>(key: K, value: OpportunityFilters[K]) => {
    setFilters((prev) => ({ ...prev, [key]: value }));
  }, []);

  const resetFilters = useCallback(() => {
    setFilters(defaultFilters);
  }, []);

  return { filters, setFilter, resetFilters };
}
