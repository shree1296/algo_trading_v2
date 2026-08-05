/**
 * ===============================================================
 * Widget State Types
 * Layer 0 — Shared Infrastructure
 * ===============================================================
 *
 * Every widget in the platform must derive its state from these types.
 * No widget should invent its own state model.
 *
 * States:
 *   Loading    ← initial mount, waiting for first data
 *   Live       ← data is current (age < STALE_AFTER_MS)
 *   Stale      ← data exists but is older than threshold
 *   Disconnected ← backend/WebSocket unavailable
 *   Error      ← data fetch failed
 *
 * ===============================================================
 */

/** Discriminated union of all possible widget states. */
export type WidgetState =
  | { status: "loading" }
  | { status: "live"; age: number; latency: number | null }
  | { status: "stale"; age: number; lastUpdate: number }
  | { status: "disconnected"; lastUpdate: number | null }
  | { status: "error"; message: string };

/** Connection state for data pipelines. */
export type ConnectionState =
  | "connected"
  | "disconnected"
  | "reconnecting"
  | "unavailable";

/**
 * Standard payload envelope for all widget data.
 *
 * T is the business data (prices, analytics, decisions, etc.).
 * The metadata fields are ALWAYS present.
 */
export interface WidgetPayload<T> {
  /** Widget display state — derived from connection + data age. */
  state: WidgetState;

  /** Business data — null when loading/error. */
  data: T | null;

  /** Human-readable error message. */
  error: string | null;

  /** Metadata for diagnostics & stale detection. */
  metadata: WidgetMetadata;
}

/** Diagnostic metadata attached to every payload. */
export interface WidgetMetadata {
  /** Server-side timestamp (epoch ms). */
  timestamp: number | null;

  /** Feed timestamp (epoch ms) — when the exchange sent the tick. */
  feedTimestamp: number | null;

  /** Client-side reception timestamp (epoch ms). */
  receivedAt: number;

  /** Monotonic sequence number for ordering. */
  sequence: number;

  /** Data age in milliseconds (now - receivedAt). */
  age: number;

  /** Server→client round-trip latency in ms. */
  latency: number | null;

  /** Connection state of the source pipeline. */
  connectionState: ConnectionState;

  /** Human-readable source identifier (e.g. "ws://index-stream", "poll://vix"). */
  source: string;
}

/** Thresholds for state transitions (milliseconds). */
export const STALE_AFTER_MS = 3_000;
export const DISCONNECTED_AFTER_MS = 10_000;

/**
 * Derive WidgetState from connection state and data age.
 */
export function deriveWidgetState(
  connectionState: ConnectionState,
  age: number,
  lastUpdate: number | null,
): WidgetState {
  switch (connectionState) {
    case "disconnected":
    case "unavailable":
      return { status: "disconnected", lastUpdate };
    case "reconnecting":
      return lastUpdate === null
        ? { status: "loading" }
        : { status: "stale", age, lastUpdate };
  }

  // connectionState === "connected"
  if (lastUpdate === null) return { status: "loading" };
  if (age > DISCONNECTED_AFTER_MS) return { status: "disconnected", lastUpdate };
  if (age > STALE_AFTER_MS) return { status: "stale", age, lastUpdate };
  return { status: "live", age, latency: null };
}

