/**
 * ===============================================================
 * useStaleDetection
 * Layer 0 — Shared Infrastructure
 * ===============================================================
 *
 * Detects when data has gone stale based on configurable thresholds.
 * Used by every widget to determine Stale/Disconnected state.
 *
 * ===============================================================
 */

import { useEffect, useRef, useState } from "react";
import { STALE_AFTER_MS, DISCONNECTED_AFTER_MS, type ConnectionState } from "../types/widget-state";

export type StaleState = "fresh" | "stale" | "disconnected";

export interface StaleDetectionResult {
  /** Current staleness state. */
  state: StaleState;

  /** Age of the data in milliseconds. */
  age: number;

  /** Time since last update (human-readable approximation). */
  ageLabel: string;

  /** Whether the data source is considered connected. */
  isConnected: boolean;
}

/**
 * Monitors staleness of data updates.
 *
 * @param lastUpdateTimestamp - Epoch ms of last received data, or null if never received.
 * @param connectionState - Current connection state of the data source.
 * @param staleThreshold - Override default stale threshold (default 3000ms).
 * @param disconnectedThreshold - Override default disconnected threshold (default 10000ms).
 */
export function useStaleDetection(
  lastUpdateTimestamp: number | null,
  connectionState: ConnectionState = "connected",
  staleThreshold: number = STALE_AFTER_MS,
  disconnectedThreshold: number = DISCONNECTED_AFTER_MS,
): StaleDetectionResult {
  const [now, setNow] = useState(Date.now);
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);

  // Tick every 1s to update age calculations
  useEffect(() => {
    intervalRef.current = setInterval(() => {
      setNow(Date.now());
    }, 1_000);
    return () => {
      if (intervalRef.current) clearInterval(intervalRef.current);
    };
  }, []);

  if (lastUpdateTimestamp === null) {
    return {
      state: "disconnected",
      age: 0,
      ageLabel: "No data",
      isConnected: connectionState === "connected",
    };
  }

  const age = now - lastUpdateTimestamp;

  // Compute human-readable age label
  let ageLabel: string;
  if (age < 1000) {
    ageLabel = `${age}ms ago`;
  } else if (age < 60000) {
    ageLabel = `${Math.floor(age / 1000)}s ago`;
  } else {
    const mins = Math.floor(age / 60000);
    const secs = Math.floor((age % 60000) / 1000);
    ageLabel = `${mins}m ${secs}s ago`;
  }

  // Determine state
  if (connectionState === "disconnected" || connectionState === "unavailable") {
    return { state: "disconnected", age, ageLabel, isConnected: false };
  }

  if (age > disconnectedThreshold) {
    return { state: "disconnected", age, ageLabel, isConnected: false };
  }

  if (age > staleThreshold) {
    return { state: "stale", age, ageLabel, isConnected: true };
  }

  return { state: "fresh", age, ageLabel, isConnected: true };
}
