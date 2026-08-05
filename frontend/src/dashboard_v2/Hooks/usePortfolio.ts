/**
 * ===============================================================
 * Portfolio Hook
 * Layer 15 Dashboard V2
 * ===============================================================
 *
 * Responsible for:
 *
 * • Fetching portfolio data
 * • Exposing loading/error state
 * • Deriving summary + positions
 *
 * ===============================================================
 */

import { useMemo } from "react";

import type {
    PortfolioPosition,
} from "../Types/portfolio";

import { getDashboardPortfolio } from "../Services/dashboardApi";
import { usePolling } from "./usePolling";

export function usePortfolio() {
    const { data, ...rest } = usePolling(getDashboardPortfolio);

    const positions = data?.positions ?? [];
    const hasPositions = positions.length > 0;
    const totalPositionValue = useMemo(
        () =>
            positions.reduce(
                (sum, p) => sum + p.currentPrice * p.quantity,
                0,
            ),
        [positions],
    );

    return {
        summary: data?.summary ?? null,
        positions,
        loading: rest.isLoading,
        error: rest.error,
        refresh: rest.refresh,
        lastUpdated: data?.timestamp ?? "",
        hasPositions,
        totalPositionValue,
    };
}

