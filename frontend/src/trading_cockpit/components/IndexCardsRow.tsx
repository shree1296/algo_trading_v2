import React, { useMemo } from 'react';
import {
  useMarketStreamTick,
  useMarketStreamConnection,
} from '../../shared/hooks/useMarketStream';
import { useStaleDetection } from '../../shared/hooks/useStaleDetection';
import { SkeletonCard } from '../../shared/components/Skeleton';
import IndexCard, { type IndexCardData } from '../../components/IndexCard';

/**
 * IndexCardsRow — atomic IndexCard row for NIFTY, BANKNIFTY, SENSEX, FINNIFTY.
 *
 * Data sources:
 *  - All index ticks → MarketStreamProvider (single source of truth)
 *
 * States:
 *  - Loading: Skeleton loaders
 *  - Live: Display values
 *  - Stale: Show "STALE" + last update time
 *  - Disconnected: Show "Market Feed Offline"
 */
const IndexCardsRow: React.FC = () => {
  const niftyTick = useMarketStreamTick('NIFTY');
  const bankniftyTick = useMarketStreamTick('BANKNIFTY');
  const sensexTick = useMarketStreamTick('SENSEX');
  const finniftyTick = useMarketStreamTick('FINNIFTY');
  const { connectionState, isConnected, latencyMs } = useMarketStreamConnection();

  // Stale detection — use last tick timestamps
  const lastNiftyUpdate = niftyTick?.timestamp ? niftyTick.timestamp * 1000 : null;
  const lastBankniftyUpdate = bankniftyTick?.timestamp ? bankniftyTick.timestamp * 1000 : null;
  const lastSensexUpdate = sensexTick?.timestamp ? sensexTick.timestamp * 1000 : null;
  const lastFinniftyUpdate = finniftyTick?.timestamp ? finniftyTick.timestamp * 1000 : null;

  const niftyStale = useStaleDetection(lastNiftyUpdate, connectionState);
  const bankniftyStale = useStaleDetection(lastBankniftyUpdate, connectionState);
  const sensexStale = useStaleDetection(lastSensexUpdate, connectionState);
  const finniftyStale = useStaleDetection(lastFinniftyUpdate, connectionState);

  // Determine overall loading state
  const isLoading = connectionState === 'reconnecting' && !niftyTick && !bankniftyTick;
  const isDisconnected = connectionState === 'disconnected' || connectionState === 'unavailable';

  // Build IndexCard props for each index
  const niftyCard: IndexCardData = useMemo(() => ({
    label: 'NIFTY 50',
    subtitle: 'Cash Index',
    spot: niftyTick?.ltp ?? null,
    change: niftyTick?.change ?? null,
    high: niftyTick?.high ?? null,
    low: niftyTick?.low ?? null,
    volume: niftyTick?.volume ?? null,
    timestamp: niftyTick?.timestamp ?? null,
    connected: isConnected,
    latencyMs,
    stale: niftyStale.state === 'stale',
    staleLabel: niftyStale.state === 'stale' ? `STALE — ${niftyStale.ageLabel}` : undefined,
  }), [niftyTick, isConnected, latencyMs, niftyStale]);

  const bankniftyCard: IndexCardData = useMemo(() => ({
    label: 'BANKNIFTY',
    subtitle: 'Cash Index',
    spot: bankniftyTick?.ltp ?? null,
    change: bankniftyTick?.change ?? null,
    high: bankniftyTick?.high ?? null,
    low: bankniftyTick?.low ?? null,
    volume: bankniftyTick?.volume ?? null,
    timestamp: bankniftyTick?.timestamp ?? null,
    connected: isConnected,
    latencyMs,
    stale: bankniftyStale.state === 'stale',
    staleLabel: bankniftyStale.state === 'stale' ? `STALE — ${bankniftyStale.ageLabel}` : undefined,
  }), [bankniftyTick, isConnected, latencyMs, bankniftyStale]);

  const sensexCard: IndexCardData = useMemo(() => ({
    label: 'SENSEX',
    subtitle: 'Cash Index',
    spot: sensexTick?.ltp ?? null,
    change: sensexTick?.change ?? null,
    high: sensexTick?.high ?? null,
    low: sensexTick?.low ?? null,
    volume: sensexTick?.volume ?? null,
    timestamp: sensexTick?.timestamp ?? null,
    connected: isConnected,
    latencyMs,
    stale: sensexStale.state === 'stale',
    staleLabel: sensexStale.state === 'stale' ? `STALE — ${sensexStale.ageLabel}` : undefined,
  }), [sensexTick, isConnected, latencyMs, sensexStale]);

  const finniftyCard: IndexCardData = useMemo(() => ({
    label: 'FINNIFTY',
    subtitle: 'Cash Index',
    spot: finniftyTick?.ltp ?? null,
    change: finniftyTick?.change ?? null,
    high: finniftyTick?.high ?? null,
    low: finniftyTick?.low ?? null,
    volume: finniftyTick?.volume ?? null,
    timestamp: finniftyTick?.timestamp ?? null,
    connected: isConnected,
    latencyMs,
    stale: finniftyStale.state === 'stale',
    staleLabel: finniftyStale.state === 'stale' ? `STALE — ${finniftyStale.ageLabel}` : undefined,
  }), [finniftyTick, isConnected, latencyMs, finniftyStale]);

  // ── Loading state — show skeleton cards ──────────────────────────────
  if (isLoading) {
    return (
      <section>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          <SkeletonCard rows={3} />
          <SkeletonCard rows={3} />
          <SkeletonCard rows={3} />
          <SkeletonCard rows={3} />
        </div>
      </section>
    );
  }

// ── Disconnected state ──────────────────────────────────────────────
  if (isDisconnected && !niftyTick && !bankniftyTick) {
    return (
      <section>
        <div
          style={{
            background: "#11151C",
            border: "1px solid #262F3D",
            borderRadius: 16,
            padding: 24,
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            justifyContent: "center",
            gap: 12,
            minHeight: 200,
          }}
        >
          <div
            style={{
              width: 32,
              height: 32,
              borderRadius: "50%",
              border: "2px solid #EF4444",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
            }}
          >
            <span style={{ color: "#EF4444", fontSize: 16, fontWeight: 900 }}>!</span>
          </div>
          <div
            style={{
              color: "#EF4444",
              fontSize: 11,
              fontWeight: 900,
              textTransform: "uppercase",
              letterSpacing: "0.08em",
            }}
          >
            Market Feed Offline
          </div>
          <button
            onClick={() => window.location.reload()}
            style={{
              background: "#EF444420",
              color: "#EF4444",
              border: "1px solid #EF444444",
              borderRadius: 999,
              padding: "6px 16px",
              fontSize: 9,
              fontWeight: 900,
              textTransform: "uppercase",
              letterSpacing: "0.1em",
              cursor: "pointer",
            }}
          >
            Reconnect...
          </button>
        </div>
      </section>
    );
  }

  // ── Live / Stale state ──────────────────────────────────────────────
  return (
    <section>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <IndexCard data={niftyCard} />
        <IndexCard data={bankniftyCard} />
        <IndexCard data={sensexCard} />
        <IndexCard data={finniftyCard} />
      </div>
    </section>
  );
};

export default React.memo(IndexCardsRow);
