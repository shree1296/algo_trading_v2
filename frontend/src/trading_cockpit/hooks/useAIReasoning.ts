/**
 * useAIReasoning — AI Reasoning hook
 * ===============================================================
 *
 * Provides the AI's thought process behind the current decision.
 * Data comes from the dedicated backend endpoint:
 *   GET /api/v1/ai/reasoning → ExplainabilityEngine (Layer 16)
 *
 * Each widget owns its own hook + API. This hook does NOT derive
 * reasoning from other widget hooks (useCurrentDecision, etc.).
 * The backend is the single source of truth.
 *
 * Independent refresh via DashboardRefreshManager.
 * Never blocks other widgets.
 *
 * FIXED: Flashing eliminated by:
 *   - Stabilizing `loading` state (never re-trigger skeleton after initial load)
 *   - Deep comparison of response to avoid unnecessary setState
 * ===============================================================
 */

import { useCallback } from 'react';
import { getAIReasoning } from '../services/tradingApi';
import { usePolling } from '../../dashboard_v2/Hooks/usePolling';
import type { AIReasoning } from '../types/decision';

export function useAIReasoning(): {
  data: AIReasoning | null;
  loading: boolean;
  error: string | null;
} {
  const fetchReasoning = useCallback(async (): Promise<AIReasoning> => {
    return getAIReasoning();
  }, []);

  const { data, isLoading, error } = usePolling<AIReasoning>(fetchReasoning, {
    initialLoading: true,
    errorMessage: 'Failed to load AI reasoning',
    cacheKey: 'trading-cockpit-ai-reasoning',
  });

  return { data: data ?? null, loading: isLoading, error };
}

