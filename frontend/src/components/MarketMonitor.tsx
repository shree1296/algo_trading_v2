import React from 'react';
import { useMarketMonitorData } from '../hooks/useMarketMonitorData';
import MarketMonitorHeader from './MarketMonitorHeader';
import IndicesSection from './IndicesSection';
import OptionChainMonitor from './OptionChainMonitor';
import DiagnosticsPanel from './DiagnosticsPanel';

/**
 * MarketMonitor — Read-only passive visualization client.
 *
 * Displays live market data from backend Layer 0–23 via:
 *  - WebSocket (read-only) for NIFTY / BANKNIFTY ticks
 *  - HTTP GET polling for INDIA VIX and backend health
 *
 * Contains NO:
 *  - Trading / execution logic
 *  - AI / prediction / learning
 *  - Order placement
 *  - Business logic or financial calculations
 *  - POST / PUT / DELETE calls
 *  - State-mutating writes to backend
 */
const MarketMonitor: React.FC = () => {
  const data = useMarketMonitorData();

  return (
    <div className="flex flex-col gap-8 p-8 bg-white min-h-screen">
      {/* READ ONLY Banner + Header Info */}
      <MarketMonitorHeader diagnostics={data.diagnostics} />

      {/* Index Cards: NIFTY, BANKNIFTY, INDIA VIX */}
      <IndicesSection data={data} />

      {/* Option Chains */}
      <section>
        <h2 className="text-xl font-bold text-slate-900 mb-4">Option Chains</h2>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <OptionChainMonitor
            title="NIFTY 50"
            chainData={data.optionChains.nifty}
            expiryApiPath="/api/v1/market/nifty-expiries"
            pcr={data.analytics.nifty?.pcr ?? null}
            maxPain={data.analytics.nifty?.max_pain ?? null}
          />
          <OptionChainMonitor
            title="BANKNIFTY"
            chainData={data.optionChains.banknifty}
            expiryApiPath="/api/v1/market/banknifty-expiries"
            pcr={data.analytics.banknifty?.pcr ?? null}
            maxPain={data.analytics.banknifty?.max_pain ?? null}
          />
        </div>
      </section>

      {/* Diagnostics Panel */}
      <DiagnosticsPanel diagnostics={data.diagnostics} />

      {/* Footer */}
      <div className="border-t border-slate-100 pt-4 mt-4 flex items-center justify-between text-[10px] text-slate-400 font-mono">
        <span>MARKET MONITOR · READ ONLY</span>
        <span>Build: {data.diagnostics.backendVersion || '--'}</span>
        <span>API v1</span>
        <span>Last Refresh: {new Date(data.diagnostics.lastRefreshTime).toLocaleTimeString('en-IN', { hour12: false })}</span>
      </div>
    </div>
  );
};

export default MarketMonitor;

