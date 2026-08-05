import { useEffect, useRef } from 'react';

export const DASHBOARD_REFRESH_EVENT = 'dashboard-refresh';

// Centralized dashboard refresh scheduler. All dashboard hooks should
// subscribe to the refresh event so only one timer is active.
export function useDashboardRefreshManager() {
  const intervalIdRef = useRef<number | null>(null);

  useEffect(() => {
    const tick = () => {
      window.dispatchEvent(
        new CustomEvent(DASHBOARD_REFRESH_EVENT, {
          detail: { timestamp: Date.now() },
        })
      );
    };

    intervalIdRef.current = window.setInterval(tick, 1000);

    return () => {
      if (intervalIdRef.current !== null) {
        window.clearInterval(intervalIdRef.current);
        intervalIdRef.current = null;
      }
    };
  }, []);
}

export function useDashboardRefreshListener(callback: () => void) {
  useEffect(() => {
    const listener = () => callback();
    window.addEventListener(DASHBOARD_REFRESH_EVENT, listener);
    return () => {
      window.removeEventListener(DASHBOARD_REFRESH_EVENT, listener);
    };
  }, [callback]);
}


