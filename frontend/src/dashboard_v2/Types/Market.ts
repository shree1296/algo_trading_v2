export interface MarketStatusPayload {

    capital?: number | null;

    dailyPnL?: number | null;

    availableMargin?: number | null;

    marketStatus: string;

    nifty?: number | null;

    bankNifty?: number | null;

    sensex?: number | null;

    finNifty?: number | null;

    midcpnifty?: number | null;

    bankex?: number | null;

    currentTime: string;

    aiVersion?: string | null;

    brokerStatus?: string | null;

    latencyMs?: number | null;

    data_status?: {
        capital?: string;
        dailyPnL?: string;
        availableMargin?: string;
        latencyMs?: string;
        aiVersion?: string;
    };
}
