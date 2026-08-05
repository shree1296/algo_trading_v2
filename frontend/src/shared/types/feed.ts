/**
 * ===============================================================
 * Market Feed Types
 * Layer 0 — Shared Infrastructure
 * ===============================================================
 *
 * Standard types for market data ticks, streaming snapshots,
 * and analytics updates. These types are consumed by the
 * MarketStreamProvider and all downstream widgets.
 *
 * ===============================================================
 */

import type { ConnectionState } from "./widget-state";

/** A single market tick (spot price, volume, OI). */
export interface MarketTick {
  /** Instrument ID (e.g. "NIFTY"). */
  instrumentId: string;

  /** Last traded price. */
  ltp: number;

  /** Net change from previous close. */
  change?: number;

  /** Change percentage. */
  changePercent?: number;

  /** Day's high. */
  high?: number;

  /** Day's low. */
  low?: number;

  /** Traded volume. */
  volume: number;

  /** Open interest. */
  oi: number;

  /** Opening price. */
  open?: number;

  /** Previous close. */
  prevClose?: number;

  /** Server timestamp (epoch seconds or ms). */
  timestamp: number;

  /** Feed reception timestamp (epoch ms). */
  feedTimestamp?: number;

  /** Monotonic sequence number. */
  sequence?: number;

  /** Data source identifier. */
  source: string;
}

/** Market analytics snapshot (PCR, max pain, sentiment, regime). */
export interface MarketAnalytics {
  /** Instrument ID (e.g. "NIFTY", "BANKNIFTY"). */
  instrumentId: string;

  /** Put-Call Ratio. */
  pcr: number | null;

  /** Max Pain strike. */
  maxPain: number | null;

  /** At-the-money strike. */
  atm: number;

  /** Current spot price. */
  spot: number;

  /** Market sentiment label. */
  sentiment: string;

  /** Market regime label. */
  regime: string;

  /** Chain quality score / metadata. */
  chainQuality?: Record<string, unknown>;

  /** Nearest expiry date. */
  expiry: string | null;

  /** Timestamp of this analytics computation. */
  timestamp: number;

  /** Data source identifier. */
  source: string;
}

/** An option chain entry (single strike row). */
export interface OptionChainEntry {
  strike: number;
  expiry: string;
  ce_ltp: number;
  ce_oi: number;
  ce_volume: number;
  ce_iv?: number;
  pe_ltp: number;
  pe_oi: number;
  pe_volume: number;
  pe_iv?: number;
  [key: string]: unknown;
}

/** Full option chain for an instrument. */
export interface OptionChainSnapshot {
  instrumentId: string;
  atm: number;
  spot: number;
  pcr: number | null;
  maxPain: number | null;
  expiry: string | null;
  chain: OptionChainEntry[];
  timestamp: number;
  source: string;
}

/** Envelope for all feed messages. */
export interface FeedMessage {
  type: "tick" | "snapshot" | "analytics" | "option_chain" | "heartbeat";
  instrumentId?: string;
  symbol?: string;
  data: unknown;
  server_ts?: number;
  sequence?: number;
}

/** Summary of overall market stream connection health. */
export interface MarketStreamHealth {
  connectionState: ConnectionState;
  connectedAt: number | null;
  lastTickAt: number | null;
  lastHeartbeatAt: number | null;
  ticksReceived: number;
  reconnectAttempts: number;
  latencyMs: number | null;
}

