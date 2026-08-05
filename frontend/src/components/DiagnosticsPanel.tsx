import React from 'react';
import { Wifi, WifiOff, Activity, Clock, Layers, Server, BarChart3, Radio } from 'lucide-react';
import type { DiagnosticsData } from '../hooks/useMarketMonitorData';

interface Props {
  diagnostics: DiagnosticsData;
}

const DiagnosticsPanel: React.FC<Props> = ({ diagnostics }) => {
  const wsColor = diagnostics.webSocketState === 'CONNECTED' ? 'text-emerald-500' : 'text-rose-500';
  const wsBg = diagnostics.webSocketState === 'CONNECTED' ? 'bg-emerald-50 border-emerald-200' : 'bg-rose-50 border-rose-200';
  const wsDot = diagnostics.webSocketState === 'CONNECTED' ? 'bg-emerald-500 animate-pulse' : 'bg-rose-500';

  const items = [
    {
      label: 'Backend Version',
      value: diagnostics.backendVersion,
      icon: Server,
      color: 'text-indigo-500',
    },
    {
      label: 'WebSocket',
      value: diagnostics.webSocketState,
      icon: diagnostics.webSocketState === 'CONNECTED' ? Wifi : WifiOff,
      color: wsColor,
      customBadge: (
        <div className={`flex items-center gap-1.5 px-2 py-1 rounded-full border text-[10px] font-bold uppercase tracking-wider ${wsBg} ${wsColor}`}>
          <div className={`h-1.5 w-1.5 rounded-full ${wsDot}`} />
          {diagnostics.webSocketState}
        </div>
      ),
    },
    {
      label: 'Connected Since',
      value: diagnostics.connectedSince ?? '--',
      icon: Clock,
      color: 'text-blue-500',
    },
    {
      label: 'Tick Rate',
      value: `${diagnostics.tickRatePerSec} /sec`,
      icon: Radio,
      color: 'text-emerald-500',
    },
    {
      label: 'Tick Latency',
      value: diagnostics.latencyMs != null ? `${diagnostics.latencyMs}ms` : '--',
      icon: Activity,
      color: diagnostics.latencyMs != null && diagnostics.latencyMs < 50 ? 'text-emerald-500' : diagnostics.latencyMs != null && diagnostics.latencyMs < 100 ? 'text-amber-500' : 'text-rose-500',
    },
    {
      label: 'Subscriptions',
      value: diagnostics.subscriptionCount.toLocaleString(),
      icon: Layers,
      color: 'text-purple-500',
    },
    {
      label: 'Current ATM (NIFTY)',
      value: diagnostics.currentAtm.nifty.toLocaleString(),
      icon: BarChart3,
      color: 'text-amber-500',
    },
    {
      label: 'Current ATM (BANKNIFTY)',
      value: diagnostics.currentAtm.banknifty.toLocaleString(),
      icon: BarChart3,
      color: 'text-amber-500',
    },
    {
      label: 'Market Open',
      value: diagnostics.marketOpen ? 'YES' : 'NO',
      icon: Activity,
      color: diagnostics.marketOpen ? 'text-emerald-500' : 'text-slate-400',
    },
    {
      label: 'Backend Uptime',
      value: diagnostics.backendUptime > 0 ? `${Math.floor(diagnostics.backendUptime / 60)}m ${Math.floor(diagnostics.backendUptime % 60)}s` : '--',
      icon: Clock,
      color: 'text-blue-500',
    },
    {
      label: 'Layer 1 Status',
      value: diagnostics.layer1Status,
      icon: Layers,
      color: diagnostics.layer1Status === 'HEALTHY' ? 'text-emerald-500' : 'text-amber-500',
    },
    {
      label: 'Layer 2 Status',
      value: diagnostics.layer2Status,
      icon: Layers,
      color: diagnostics.layer2Status === 'HEALTHY' ? 'text-emerald-500' : 'text-amber-500',
    },
    {
      label: 'Last Refresh',
      value: new Date(diagnostics.lastRefreshTime).toLocaleTimeString('en-IN', { hour12: false }),
      icon: Clock,
      color: 'text-slate-400',
    },
  ];

  return (
    <section>
      <h2 className="text-lg font-bold text-slate-900 mb-4 flex items-center gap-2">
        <Activity size={18} className="text-slate-400" />
        Diagnostics
      </h2>
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-3">
        {items.map((item) => (
          <div
            key={item.label}
            className="bg-white border border-slate-200 rounded-lg p-3 shadow-sm hover:shadow-md transition-shadow"
          >
            <div className="flex items-center gap-2 mb-2">
              <item.icon size={14} className={item.color} />
              <span className="text-[10px] uppercase tracking-widest font-bold text-slate-400">
                {item.label}
              </span>
            </div>
            {item.customBadge ? (
              item.customBadge
            ) : (
              <p className={`text-sm font-bold font-mono ${item.color}`}>{item.value}</p>
            )}
          </div>
        ))}
      </div>

      {/* Backend Connection Banner */}
      <div className="mt-4 flex items-center gap-2 px-4 py-2 bg-slate-50 border border-slate-200 rounded-lg">
        <Server size={14} className={diagnostics.backendReachable ? 'text-emerald-500' : 'text-rose-500'} />
        <span className="text-xs font-bold uppercase tracking-widest text-slate-500">
          Backend: {diagnostics.backendReachable ? 'Reachable' : 'Unreachable'}
        </span>
        <div className={`ml-auto h-2 w-2 rounded-full ${diagnostics.backendReachable ? 'bg-emerald-500 animate-pulse' : 'bg-rose-500'}`} />
      </div>
    </section>
  );
};

export default DiagnosticsPanel;

