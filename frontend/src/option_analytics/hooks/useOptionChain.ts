import { usePollingWithParams } from "./usePollingWithParams";
import { getOptionChain } from "../services/optionAnalyticsApi";
import type { OptionChainResponse } from "../types/option_chain";

const DEFAULT: OptionChainResponse = { instrument: "", expiry: "", spot: 0, atm: 0, chain: [], updatedAt: "" };

export function useOptionChain() {
  return usePollingWithParams(getOptionChain, 500, DEFAULT);
}
