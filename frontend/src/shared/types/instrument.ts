/**
 * ===============================================================
 * Generic Instrument Model
 * Layer 0 — Shared Infrastructure
 * ===============================================================
 *
 * Defines a generic instrument model that can represent any
 * tradable asset: Index, Stock, Future, Option, ETF.
 *
 * Instead of hardcoding NIFTY / BANKNIFTY as special cases,
 * we register them as instruments and build the market stream
 * around this generic model. Adding new instruments (stock
 * options, futures, ETFs) becomes a configuration change.
 *
 * ===============================================================
 */

export type InstrumentType =
  | "INDEX"
  | "STOCK"
  | "FUTURE"
  | "OPTION"
  | "ETF";

export interface Instrument {
  /** Unique system-wide identifier (e.g. "NIFTY", "RELIANCE", "BANKNIFTY-24DEC-50000-CE"). */
  id: string;

  /** Human-readable display symbol. */
  symbol: string;

  /** Instrument category. */
  type: InstrumentType;

  /** Base asset for derivatives (e.g. "NIFTY" for options). */
  base?: string;

  /** Strike price (options/futures). */
  strike?: number;

  /** Expiry date ISO string (options/futures). */
  expiry?: string;

  /** Option type (CE/PE) for options. */
  optionType?: "CE" | "PE";

  /** Lot size. */
  lotSize?: number;

  /** Tick size / minimum price increment. */
  tickSize?: number;

  /** Exchange where this instrument trades. */
  exchange?: string;

  /** User-friendly display label. */
  displayName: string;

  /** Metadata flags. */
  isActive: boolean;
  isTradable: boolean;

  /** Pipeline layer number (sent by backend signal payload). */
  layer?: number;

  /** AI model version (sent by backend signal payload). */
  model_version?: string;
}

/**
 * Pre-registered core indices.
 * These are always available.
 */
export const CORE_INSTRUMENTS: Instrument[] = [
  {
    id: "NIFTY",
    symbol: "NIFTY",
    type: "INDEX",
    displayName: "NIFTY 50",
    exchange: "NSE",
    isActive: true,
    isTradable: false,
    lotSize: 1,
    tickSize: 0.05,
  },
  {
    id: "BANKNIFTY",
    symbol: "BANKNIFTY",
    type: "INDEX",
    displayName: "BANKNIFTY",
    exchange: "NSE",
    isActive: true,
    isTradable: false,
    lotSize: 1,
    tickSize: 0.05,
  },
  {
    id: "INDIA_VIX",
    symbol: "INDIA VIX",
    type: "INDEX",
    displayName: "INDIA VIX",
    exchange: "NSE",
    isActive: true,
    isTradable: false,
    lotSize: 1,
    tickSize: 0.01,
  },
];

export interface InstrumentRegistry {
  /** All registered instruments, keyed by id. */
  byId: Map<string, Instrument>;

  /** Instruments grouped by type. */
  byType: Map<InstrumentType, Instrument[]>;

  /** Lookup by display symbol. */
  bySymbol: Map<string, Instrument>;
}

