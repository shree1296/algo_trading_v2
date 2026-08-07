import { useWidgetData } from "../shared/useWidgetData";
import { getScannerStatus, getScannerRuntime, getScannerCandidates } from "./scannerApi";
import type { ScannerStatus, ScannerRuntime, ScannerCandidates } from "./types";

export function useScannerStatus() {
  return useWidgetData<ScannerStatus>(getScannerStatus, "Failed to load scanner status");
}

export function useScannerRuntime() {
  return useWidgetData<ScannerRuntime>(getScannerRuntime, "Failed to load scanner runtime");
}

export function useScannerCandidates() {
  return useWidgetData<ScannerCandidates>(
    getScannerCandidates,
    "Failed to load scanner candidates",
  );
}
