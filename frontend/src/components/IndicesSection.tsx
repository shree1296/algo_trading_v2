import React from 'react';
import IndexCard, { type IndexCardData } from './IndexCard';
import type { MarketMonitorData } from '../hooks/useMarketMonitorData';

interface Props {
  data: MarketMonitorData;
}

const IndicesSection: React.FC<Props> = ({ data }) => {
  const niftyCard: IndexCardData = {
    label: 'NIFTY 50',
    subtitle: 'Cash Index',
    spot: data.nifty?.ltp ?? null,
    change: null, // Backend doesn't expose change on tick, could be derived if needed
    high: null,
    low: null,
    volume: data.nifty?.volume ?? null,
    timestamp: data.nifty?.timestamp ?? null,
    connected: data.diagnostics.webSocketState === 'CONNECTED',
    latencyMs: data.diagnostics.latencyMs,
  };

  const bankniftyCard: IndexCardData = {
    label: 'BANKNIFTY',
    subtitle: 'Cash Index',
    spot: data.banknifty?.ltp ?? null,
    change: null,
    high: null,
    low: null,
    volume: data.banknifty?.volume ?? null,
    timestamp: data.banknifty?.timestamp ?? null,
    connected: data.diagnostics.webSocketState === 'CONNECTED',
    latencyMs: data.diagnostics.latencyMs,
  };

  const vixCard: IndexCardData = {
    label: 'INDIA VIX',
    subtitle: 'Volatility Index',
    spot: data.vix?.spot ?? null,
    change: data.vix?.change ?? null,
    high: data.vix?.high ?? null,
    low: data.vix?.low ?? null,
    volume: data.vix?.volume ?? null,
    timestamp: data.vix?.timestamp ?? null,
    connected: data.diagnostics.backendReachable,
    latencyMs: null,
  };

  return (
    <section>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        <IndexCard data={niftyCard} />
        <IndexCard data={bankniftyCard} />
        <IndexCard data={vixCard} />
      </div>
    </section>
  );
};

export default IndicesSection;

