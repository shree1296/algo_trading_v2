import type { Instrument } from "../../shared/types/instrument";

export interface InstitutionalReason {
    label: string;
    passed: boolean;
}

export interface CurrentDecisionPayload {
    state: string;
    status:
        | "CONNECTING"
        | "OFFLINE"
        | "PROCESSING"
        | "LIVE"
        | "MARKET_CLOSED"
        | "STALE"
        | "ERROR";
    action: string;
    symbol: string;
    probability: number | null;
    confidence: number | null;
    risk: string;
    adaptive: string;
    executionStatus: string;
    institutionalReasons: InstitutionalReason[];
    marketStatus: string;
    signalTimestamp: string | null;
    signalId: string | null;
    rejectedBy: string | null;
    rejectionReason: string | null;
    rejectionRule: string | null;
    traceId: string | null;

    // ── Aggregated runtime fields (owned by backend CurrentDecisionService) ──
    brainScore: number | null;
    scannerScore: number | null;
    liquidity: string;
    eventName: string | null;
    pipeline: Array<{ id: string; label: string; status: string }>;

    // ── Timestamp/freshness fields ──────────────────────────────
    latencyMs?: number;
    decisionAgeMs?: number;
    stateAgeMs?: number;
    lastUpdated?: string;

    // ── Canonical instrument identity (future-proof) ────────────
    instrument?: Instrument;
}
