import { usePolling } from "./usePolling";
import { getDebugEndpoints } from "../services/monitoringApi";
import type { DebugEndpointsResponse } from "../services/monitoringApi";

const DEFAULT: DebugEndpointsResponse = { status: "", timestamp: "", endpoints: [] };

export function useDebugEndpoints() {
  return usePolling(getDebugEndpoints, 5000, DEFAULT);
}
