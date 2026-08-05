/**
 * ===============================================================
 * useSystemHealthRibbon — System Health hook
 * ===============================================================
 *
 * Provides system health status for the bottom ribbon.
 * Sources data from the real backend monitoring API.
 *
 * Independent refresh via DashboardRefreshManager.
 * Never blocks other widgets.
 * ===============================================================
 */

import { useCallback } from 'react';
import { getSystemHealth } from '../services/tradingApi';
import type { MonitoringHealthResponse } from '../services/tradingApi';
import { usePolling } from '../../dashboard_v2/Hooks/usePolling';
import type { SystemHealth, HealthStatus } from '../types/health';

/**
 * Map backend health status strings ('healthy', 'warning', 'critical', 'unknown')
 * to frontend HealthStatus ('GREEN', 'YELLOW', 'RED').
 */
function mapStatus(status: string | undefined | null, fallback: HealthStatus = 'YELLOW'): HealthStatus {
  if (!status) return fallback;
  const s = status.toLowerCase();
  if (s === 'healthy' || s === 'green') return 'GREEN';
  if (s === 'warning' || s === 'yellow') return 'YELLOW';
  if (s === 'critical' || s === 'red') return 'RED';
  return fallback;
}

export function useSystemHealthRibbon(): {
  health: SystemHealth | null;
  loading: boolean;
  overall: HealthStatus;
} {
  const fetchSystemHealth = useCallback(async (): Promise<SystemHealth> => {
    const resp: MonitoringHealthResponse = await getSystemHealth();

    return {
      marketFeed: mapStatus(resp.feed?.status),
      broker: mapStatus(resp.broker?.status),
      execution: mapStatus(resp.runtime?.status),
      learning: mapStatus(resp.learning?.status),
      latency: mapStatus(resp.latency?.status, 'GREEN'),
      eventBus: mapStatus(resp.eventBus?.status),
      database: mapStatus(resp.database?.status),
      cpu: mapStatus(resp.cpu?.status),
      memory: mapStatus(resp.memory?.status),
    };
  }, []);

  const { data, isLoading } = usePolling<SystemHealth>(fetchSystemHealth, {
    initialLoading: true,
    errorMessage: 'Failed to load system health',
    cacheKey: 'trading-cockpit-system-health',
  });

  const health = data ?? null;
  const overall: HealthStatus = health
    ? (Object.values(health) as HealthStatus[]).includes('RED')
      ? 'RED'
      : (Object.values(health) as HealthStatus[]).includes('YELLOW')
        ? 'YELLOW'
        : 'GREEN'
    : 'YELLOW';

  return { health, loading: isLoading, overall };
}
