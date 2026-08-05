/**
 * ===============================================================
 * useConnectionState
 * Layer 0 — Shared Infrastructure
 * ===============================================================
 *
 * Tracks WebSocket connection health with heartbeat monitoring.
 * Used by the MarketStreamProvider to expose connection state.
 *
 * ===============================================================
 */

import { useEffect, useRef, useState, useCallback } from "react";
import type { ConnectionState } from "../types/widget-state";

export interface ConnectionStateResult {
  /** Current connection state. */
  state: ConnectionState;

  /** Timestamp (epoch ms) when the connection was established. */
  connectedAt: number | null;

  /** Timestamp of last received heartbeat. */
  lastHeartbeatAt: number | null;

  /** Number of reconnection attempts since last successful connection. */
  reconnectAttempts: number;

  /** Manually trigger reconnection. */
  reconnect: () => void;
}

/**
 * Monitors WebSocket connection health via heartbeats.
 *
 * @param isConnected - Whether the WebSocket is currently open.
 * @param heartbeatInterval - Expected heartbeat interval in ms from the server.
 * @param missedHeartbeatThreshold - Number of missed heartbeats before considering disconnected.
 */
export function useConnectionState(
  isConnected: boolean,
  heartbeatInterval: number = 5_000,
  missedHeartbeatThreshold: number = 3,
): ConnectionStateResult {
  const [state, setState] = useState<ConnectionState>("disconnected");
  const [connectedAt, setConnectedAt] = useState<number | null>(null);
  const [lastHeartbeatAt, setLastHeartbeatAt] = useState<number | null>(null);
  const [reconnectAttempts, setReconnectAttempts] = useState(0);
  const heartbeatTimerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const missedHeartbeatsRef = useRef(0);

  // Track connection state transitions
  useEffect(() => {
    if (isConnected) {
      setState("connected");
      setConnectedAt(Date.now());
      setLastHeartbeatAt(Date.now());
      setReconnectAttempts(0);
      missedHeartbeatsRef.current = 0;
    } else {
      setState((prev) => {
        if (prev === "connected" || prev === "reconnecting") {
          setReconnectAttempts((c) => c + 1);
          return "reconnecting";
        }
        return "disconnected";
      });
    }
  }, [isConnected]);

  // Heartbeat monitoring: expect regular heartbeats from the server
  useEffect(() => {
    if (!isConnected) {
      if (heartbeatTimerRef.current) {
        clearInterval(heartbeatTimerRef.current);
        heartbeatTimerRef.current = null;
      }
      return;
    }

    heartbeatTimerRef.current = setInterval(() => {
      missedHeartbeatsRef.current += 1;
      if (missedHeartbeatsRef.current >= missedHeartbeatThreshold) {
        setState("disconnected");
        setLastHeartbeatAt(null);
      }
    }, heartbeatInterval);

    return () => {
      if (heartbeatTimerRef.current) {
        clearInterval(heartbeatTimerRef.current);
        heartbeatTimerRef.current = null;
      }
    };
  }, [isConnected, heartbeatInterval, missedHeartbeatThreshold]);

  // Register a heartbeat (called when a heartbeat message is received)
  const registerHeartbeat = useCallback(() => {
    setLastHeartbeatAt(Date.now());
    missedHeartbeatsRef.current = 0;
    if (state === "reconnecting" || state === "disconnected") {
      setState("connected");
      setConnectedAt(Date.now());
    }
  }, [state]);

  const reconnect = useCallback(() => {
    setState("reconnecting");
    setReconnectAttempts((c) => c + 1);
  }, []);

  return {
    state,
    connectedAt,
    lastHeartbeatAt,
    reconnectAttempts,
    reconnect,
  };
}
