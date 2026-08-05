/**
 * ===============================================================
 * useOpportunityQueue — Opportunity Queue hook
 * ===============================================================
 *
 * Provides candidates waiting for execution.
 * Sources data from the WebSocket stream (useTradingCockpitStream).
 *
 * Independent refresh via DashboardRefreshManager.
 * Never blocks other widgets.
 * ===============================================================
 */

import { useMemo } from 'react';
import { useTradingCockpitStream } from '../../dashboard_v2/Hooks/useTradingCockpitStream';
import type { OpportunityItem } from '../types/scanner';
import { timeOf } from '../../dashboard_v2/Hooks/useTradingCockpitStream';

export function useOpportunityQueue(): {
  opportunities: OpportunityItem[];
  loading: boolean;
  error: string | null;
} {
  const snapshot = useTradingCockpitStream();

  const opportunities = useMemo<OpportunityItem[]>(() => {
    return snapshot.trades
      .filter((t) => t.status === 'Running')
      .slice(0, 10)
      .map((t) => ({
        symbol: t.symbol,
        type: t.side,
        probability: parseInt(t.steps[0]?.value) || 0,
        time: t.time,
        countdown: 0,
        state: t.status === 'Running' ? 'EXECUTING' : t.status === 'Rejected' ? 'EXPIRED' : 'READY',
        reason: t.steps[0]?.metric || 'Awaiting execution',
      }));
  }, [snapshot.trades]);

  return {
    opportunities,
    loading: !snapshot.connected,
    error: null,
  };
}

export { timeOf };
