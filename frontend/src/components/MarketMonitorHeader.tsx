import React from 'react';
import { ShieldCheck, Server, Wifi, WifiOff } from 'lucide-react';
import type { DiagnosticsData } from '../hooks/useMarketMonitorData';

interface Props {
  diagnostics: DiagnosticsData;
}

const MarketMonitorHeader: React.FC<Props> = ({ diagnostics }) => {
  return (
    <div className="border-b border-slate-200 pb-4 mb-6">
      {/* READ ONLY Banner */}
      <div className="bg-amber-50 border border-amber-200 rounded-lg px-4 py-2 mb-4 flex items-center gap-3">
        <ShieldCheck size={18} className="text-amber-600" />
        <span className="text-xs font-bold uppercase tracking-[0.15em] text-amber-700">
          MARKET MONITOR — READ ONLY — No Trading · No AI · No Learning · No Orders
        </span>
      </div>

      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-black text-slate-900 tracking-tight flex items-center gap-2">
            <ShieldCheck size={22} className="text-emerald-500" />
            Market Monitor
          </h1>
          <p className="text-[10px] text-slate-500 uppercase tracking-widest font-semibold mt-0.5">
            Live Market Data Visualization · Backend Layer 0–23
          </p>
        </div>

        <div className="flex items-center gap-6">
          {/* Build */}
          <div className="flex items-center gap-2 text-[10px] text-slate-500">
            <Server size={12} className="text-indigo-400" />
            <span className="font-bold uppercase tracking-wider">Build:</span>
            <span className="font-mono font-bold">{diagnostics.backendVersion || '--'}</span>
          </div>

          {/* Backend Status */}
          <div className="flex items-center gap-2 text-[10px]">
            <div className={`h-1.5 w-1.5 rounded-full ${diagnostics.backendReachable ? 'bg-emerald-500 animate-pulse' : 'bg-rose-500'}`} />
            <span className="font-bold uppercase tracking-wider text-slate-500">Backend:</span>
            <span className={`font-bold ${diagnostics.backendReachable ? 'text-emerald-600' : 'text-rose-600'}`}>
              {diagnostics.backendReachable ? 'Connected' : 'Disconnected'}
            </span>
          </div>

          {/* Feed Status */}
          <div className="flex items-center gap-2 text-[10px]">
            {diagnostics.webSocketState === 'CONNECTED' ? (
              <Wifi size={12} className="text-emerald-500" />
            ) : (
              <WifiOff size={12} className="text-amber-500" />
            )}
            <span className="font-bold uppercase tracking-wider text-slate-500">Feed:</span>
            <span className={`font-bold ${diagnostics.webSocketState === 'CONNECTED' ? 'text-emerald-600' : 'text-amber-600'}`}>
              {diagnostics.webSocketState}
            </span>
          </div>

          {/* Refresh Time */}
          <div className="text-[10px] text-slate-400 font-mono bg-slate-50 border border-slate-200 px-2 py-1 rounded">
            {new Date(diagnostics.lastRefreshTime).toLocaleTimeString('en-IN', { hour12: false })}
          </div>
        </div>
      </div>
    </div>
  );
};

export default MarketMonitorHeader;

