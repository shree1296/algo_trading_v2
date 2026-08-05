/**
 * useOptionChain — polls option-chain REST APIs every 2.5s
 * and returns live CE/PE strike data for NIFTY & BANKNIFTY.
 */
import { useEffect, useState, useCallback, useRef } from "react";
import axios from "axios";
import { API_BASE } from "../../config/api";
import { useDashboardRefreshListener } from "./useDashboardRefreshManager";

// ── Types ────────────────────────────────────────────────────────────

export interface OptionChainRow {
  strike: number;
  expiry: string;
  ce_ltp: number;
  ce_oi: number;
  ce_volume: number;
  ce_change_oi: number;
  ce_iv: number | null;
  ce_greeks: Record<string, unknown> | null;
  pe_ltp: number;
  pe_oi: number;
  pe_volume: number;
  pe_change_oi: number;
  pe_iv: number | null;
  pe_greeks: Record<string, unknown> | null;
  liquidity: string;
  moneyness: string;
  strike_distance: number;
  distance_pct: number;
}

export interface OptionChainResponse {
  symbol: string;
  expiry: string | null;
  spot: number;
  atm: number;
  chain: OptionChainRow[];
  pcr: number | null;
  pcr_sentiment: string | null;
  max_pain: number | null;
  flow_bias: string | null;
  gamma_zones: unknown[];
  strike_interval: number | null;
  n_strikes: number;
  chain_quality: Record<string, unknown>;
}

export interface OptionChains {
  [symbol: string]: OptionChainResponse;
}

interface UseOptionChainResult {
  optionChains: OptionChains;
  isLoading: boolean;
  error: string | null;
  refresh: () => void;
}

// ── API client ───────────────────────────────────────────────────────

const api = axios.create({ baseURL: API_BASE, timeout: 8000 });

async function fetchOptionChain(symbol: "NIFTY" | "BANKNIFTY"): Promise<OptionChainResponse> {
  const endpoint = symbol === "NIFTY" ? "/api/v1/market/nifty-option-chain" : "/api/v1/market/banknifty-option-chain";
  const resp = await api.get<OptionChainResponse>(endpoint);
  return resp.data;
}

// ── Hook ─────────────────────────────────────────────────────────────

export function useOptionChain(): UseOptionChainResult {
  const [optionChains, setOptionChains] = useState<OptionChains>({});
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const isMountedRef = useRef(true);

  const refresh = useCallback(async () => {
    setIsLoading(true);
    try {
      const [niftyResp, bankniftyResp] = await Promise.all([
        fetchOptionChain("NIFTY"),
        fetchOptionChain("BANKNIFTY"),
      ]);
      if (!isMountedRef.current) return;
      setOptionChains({
        [niftyResp.symbol]: niftyResp,
        [bankniftyResp.symbol]: bankniftyResp,
      });
      setError(null);
    } catch (e) {
      if (!isMountedRef.current) return;
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      if (isMountedRef.current) setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    isMountedRef.current = true;
    void refresh();
    return () => {
      isMountedRef.current = false;
    };
  }, [refresh]);

  useDashboardRefreshListener(refresh);

  return { optionChains, isLoading, error, refresh };
}

export default useOptionChain;

