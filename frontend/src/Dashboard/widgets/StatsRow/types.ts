/**
 * StatsRow widget types — maps to GET /api/v1/scanner/status (map_scanner_status),
 * GET /api/v1/scanner/runtime (map_scanner_runtime), and GET /api/v1/scanner/candidates.
 */

export interface ScannerStatus {
  scannerManagerId?: string | null;
  running: boolean;
  status: string;
  candidates: unknown[];
  history: unknown[];
  signals: unknown[];
  marketStatus: string;
  scannedCount: number;
  predictionCount: number;
  decisionFunnel?: Record<string, number | unknown> | null;
}

export interface ScannerRuntime {
  runtime: Record<string, unknown>;
}

export interface ScannerCandidates {
  candidates: unknown[];
}
