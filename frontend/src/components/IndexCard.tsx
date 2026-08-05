import React from 'react';
import { Wifi, WifiOff } from 'lucide-react';

export interface IndexCardData {
  label: string;
  subtitle?: string;
  spot: number | null;
  change: number | null;
  high: number | null;
  low: number | null;
  volume: number | null;
  timestamp: number | null;
  connected: boolean;
  latencyMs: number | null;
  /** When true, data is stale and should be visually indicated. */
  stale?: boolean;
  /** Label to show when data is stale (e.g. "STALE — 8s ago"). */
  staleLabel?: string;
}

interface Props {
  data: IndexCardData;
}

const IndexCard: React.FC<Props> = ({ data }) => {
  const hasData = data.spot !== null;

  const changeClass =
    data.change === null
      ? 'text-slate-400'
      : data.change >= 0
        ? 'text-emerald-500'
        : 'text-rose-500';

  const formatChange = (val: number | null): string => {
    if (val === null) return '--';
    return `${val >= 0 ? '+' : ''}${val.toFixed(2)}`;
  };

  const formatVolume = (val: number | null): string => {
    if (val === null) return '--';
    if (val >= 1_000_000) return `${(val / 1_000_000).toFixed(2)}M`;
    if (val >= 1_000) return `${(val / 1_000).toFixed(1)}K`;
    return val.toLocaleString();
  };

  const formatTime = (ts: number | null): string => {
    if (ts === null) return '--:--:--';
    const d = new Date(ts * 1000);
    return d.toLocaleTimeString('en-IN', { hour12: false });
  };

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm transition-all hover:shadow-md">
      {/* Header */}
      <div className="flex justify-between items-start mb-4">
        <div>
          <h3 className="text-lg font-bold text-slate-900 tracking-tight">{data.label}</h3>
          {data.subtitle && (
            <span className="text-[10px] bg-slate-100 text-slate-500 px-2 py-0.5 rounded border border-slate-200 font-bold uppercase tracking-widest mt-1 inline-block">
              {data.subtitle}
            </span>
          )}
        </div>
        <div className="flex items-center gap-2">
          {data.connected ? (
            <Wifi size={14} className="text-emerald-500" />
          ) : (
            <WifiOff size={14} className="text-amber-500" />
          )}
          {data.latencyMs !== null && (
            <span
              className={`text-[10px] font-mono ${
                data.latencyMs < 50
                  ? 'text-emerald-500'
                  : data.latencyMs < 100
                    ? 'text-amber-500'
                    : 'text-rose-500'
              }`}
            >
              {data.latencyMs}ms
            </span>
          )}
        </div>
      </div>

      {/* Spot Price */}
      <div className="mb-4">
        <p className="text-3xl font-black text-slate-900 font-mono tracking-tight">
          {hasData ? data.spot!.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : '---'}
        </p>
        {data.change !== null && (
          <span className={`text-sm font-bold ${changeClass}`}>
            {formatChange(data.change)}
          </span>
        )}
      </div>

      {/* Details Grid */}
      <div className="grid grid-cols-2 gap-x-4 gap-y-3">
        <div>
          <p className="text-[10px] uppercase tracking-widest font-bold text-slate-400">High</p>
          <p className="text-sm font-bold text-slate-700 font-mono">
            {data.high !== null ? data.high!.toLocaleString() : '--'}
          </p>
        </div>
        <div>
          <p className="text-[10px] uppercase tracking-widest font-bold text-slate-400">Low</p>
          <p className="text-sm font-bold text-slate-700 font-mono">
            {data.low !== null ? data.low!.toLocaleString() : '--'}
          </p>
        </div>
        <div>
          <p className="text-[10px] uppercase tracking-widest font-bold text-slate-400">Volume</p>
          <p className="text-sm font-bold text-slate-700">{formatVolume(data.volume)}</p>
        </div>
        <div>
          <p className="text-[10px] uppercase tracking-widest font-bold text-slate-400">Time</p>
          <p className="text-sm font-bold text-slate-700 font-mono">{formatTime(data.timestamp)}</p>
        </div>
      </div>
    </div>
  );
};

export default IndexCard;

