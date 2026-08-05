/**
 * ===============================================================
 * useScannerLeaderboard — Live Scanner Leaderboard hook
 * ===============================================================
 *
 * Provides the strongest live scanner opportunities.
 * Sources data from the WebSocket stream (useTradingCockpitStream).
 *
 * Independent refresh via DashboardRefreshManager.
 * Never blocks other widgets.
 * ===============================================================
 */

import { useMemo, useRef } from 'react';
import { useTradingCockpitStream } from '../../dashboard_v2/Hooks/useTradingCockpitStream';
import type { ScannerCandidate } from '../types/scanner';

export function useScannerLeaderboard(): {
  candidates: ScannerCandidate[];
  loading: boolean;
  error: string | null;
} {
  const snapshot = useTradingCockpitStream();
  const prevSymbolsRef = useRef<Set<string>>(new Set());

  const candidates = useMemo<ScannerCandidate[]>(() => {
    // Unique candidate identity: prefer canonical instrument id, then legacy fields.
    const currentSymbols = new Set(
      snapshot.candidates.map(
        (c) => c.instrumentId || `${c.symbol}-${c.strike}-${c.side}`
      )
    );

    const mapped = snapshot.candidates.map((c, i) => {
      const candidateId = c.instrumentId || `${c.symbol}-${c.strike}-${c.side}`;
      const isNew = !prevSymbolsRef.current.has(candidateId);

return {
        rank: i + 1,
        instrumentId: c.instrumentId,
        symbol: c.symbol,
        assetType: c.side,
        strategy: c.strategy,
        score: parseInt(c.brainScore) || 0,
        probability: parseInt(c.probability) || 0,
        confidence: parseInt(c.brainScore) || 0,
        liquidity: c.liquidity,
        action: c.eligible ? "BUY" : "WAIT",
        strike: c.strike,
        isNew,
        ltp: c.ltp,
        oi: c.oi,
        trend: c.trend,
        strength: c.strength,
      };
    });

    prevSymbolsRef.current = currentSymbols;

    return mapped;
  }, [snapshot.candidates]);

  return {
    candidates,
    loading: !snapshot.connected,
    error: null,
  };
}
