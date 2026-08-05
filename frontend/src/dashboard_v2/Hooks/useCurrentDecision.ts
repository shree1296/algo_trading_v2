import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { getCurrentDecision } from "../Services/dashboardApi";
import { useDashboardRefreshListener } from "./useDashboardRefreshManager";
import { useTradingCockpitStream } from "./useTradingCockpitStream";
import type { CurrentDecisionPayload } from "../Types/currentDecision";

export function useCurrentDecision() {
  const [data, setData] = useState<CurrentDecisionPayload>();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const isMountedRef = useRef(true);

  const stream = useTradingCockpitStream();

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await getCurrentDecision();
      if (!isMountedRef.current) return;
      setData(result);
    } catch (err) {
      if (!isMountedRef.current) return;
      setError(
        err instanceof Error
          ? err.message
          : "Failed to fetch current decision"
      );
    } finally {
      if (isMountedRef.current) setLoading(false);
    }
  }, []);

  // Initial load and periodic refresh via dashboard refresh manager
  useEffect(() => {
    isMountedRef.current = true;
    load();
    return () => {
      isMountedRef.current = false;
    };
  }, [load]);

  useDashboardRefreshListener(load);

  // ── Merge WebSocket events: refresh on pipeline events ──────────
  useEffect(() => {
    if (!stream.connected) return;

    const latest = stream.events.at(-1);
    if (!latest) return;

    const evt = latest.event.toUpperCase();
    if (
      evt.includes("SIGNAL") ||
      evt.includes("RISK") ||
      evt.includes("EXECUTION") ||
      evt.includes("POSITION")
    ) {
      load();
    }
  }, [stream.events, stream.connected, load]);

  return {
    data,
    loading,
    error,
    connected: stream.connected,
    lastUpdated: data?.lastUpdated,
    decisionAge: data?.decisionAgeMs,
    isStale: data?.status === "STALE",
  };
}