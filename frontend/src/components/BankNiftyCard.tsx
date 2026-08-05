import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { API_BASE } from '../config/api';
import { useIndexStream } from '../hooks/useIndexStream';
import {
  TrendingUp,
  TrendingDown,
  Activity,
  Zap,
  Shield,
  BarChart3,
  CalendarDays,
  Wifi,
  WifiOff,
} from 'lucide-react';

import OptionChainTable from './OptionChainTable';

const BankNiftyCard: React.FC = () => {
  // Live WebSocket stream for spot data, analytics, and option chain
  const { banknifty, bankniftyAnalytics, bankniftyOptionChain, connected, latencyMs } = useIndexStream();
  const bankniftySpotLtp = banknifty?.ltp ?? null;

  // Only HTTP-polled state: expiries list (fetched once, static)
  const [bankNiftyExpiries, setBankNiftyExpiries] = useState<string[]>([]);
  const [selectedBankNiftyExpiry, setSelectedBankNiftyExpiry] = useState<string>('');

  // Fetch expiries once
  useEffect(() => {
    const fetchExpiries = async () => {
      try {
        const resp = await axios.get(`${API_BASE}/api/v1/market/banknifty-expiries`);
        setBankNiftyExpiries(resp.data.expiries);
        if (resp.data.expiries.length > 0) {
          setSelectedBankNiftyExpiry(resp.data.expiries[0]);
        }
      } catch (error) {
        console.error('Error fetching BankNifty expiries:', error);
      }
    };
    fetchExpiries();
  }, []);

  // Derive display values from WebSocket data
  const analyticsData = bankniftyAnalytics;
  const optionChainData = bankniftyOptionChain;
  const hasData = bankniftySpotLtp !== null || analyticsData?.spot !== null;
  const spot = bankniftySpotLtp ?? (analyticsData?.spot || 0);

  const {
    pcr = 1,
    max_pain = 0,
    sentiment = 'NEUTRAL',
    regime: topRegime,
    chain_quality: chainQuality,
  } = analyticsData || {};

  const atm = optionChainData?.atm || (hasData && spot ? Math.round(spot / 100) * 100 : 0);
  const regime = topRegime || 'STABLE';
  const regime_confidence = chainQuality?.score ?? chainQuality?.quality ?? null;

  const StatusBadge = () => (
    <div
      className={`flex items-center gap-2 px-3 py-1 rounded-full border text-[10px] font-bold uppercase tracking-wider ${
        connected
          ? 'bg-emerald-50 border-emerald-200 text-emerald-600'
          : 'bg-amber-50 border-amber-200 text-amber-600'
      }`}
    >
      <div
        className={`h-1.5 w-1.5 rounded-full ${connected ? 'bg-emerald-500 animate-pulse' : 'bg-amber-500'}`}
      />
      {connected ? 'LIVE' : 'DATA'} : {new Date().toLocaleTimeString('en-IN', { hour12: false })}
    </div>
  );

  const LatencyBadge = () => {
    if (!connected || latencyMs === null) return null;
    const color =
      latencyMs < 50 ? 'text-emerald-500' : latencyMs < 100 ? 'text-amber-500' : 'text-rose-500';
    return <span className={`text-[9px] font-mono ${color}`}>{latencyMs}ms</span>;
  };

  const ConnectionIcon = () =>
    connected ? <Wifi size={12} className="text-emerald-500" /> : <WifiOff size={12} className="text-amber-500" />;

  const getSentimentStyles = (sent?: string) => {
    const s = (sent || 'neutral').toLowerCase();
    if (s.includes('bullish')) return { color: 'text-emerald-600', bg: 'bg-emerald-50', icon: <TrendingUp size={24} /> };
    if (s.includes('bearish')) return { color: 'text-rose-600', bg: 'bg-rose-50', icon: <TrendingDown size={24} /> };
    return { color: 'text-slate-500', bg: 'bg-slate-50', icon: <Activity size={24} /> };
  };

  const styles = getSentimentStyles(sentiment);

  if (!hasData && !analyticsData) {
    // Show a loading skeleton instead of hiding the card
    return (
      <div className="bg-white border border-slate-200 rounded-xl p-6 shadow-sm overflow-hidden relative group">
        <div className="flex justify-between items-start mb-8 relative z-10">
          <div>
            <div className="mb-3 flex items-center gap-3">
              <div className="h-6 w-24 bg-slate-100 rounded-full animate-pulse" />
            </div>
            <div className="flex items-center gap-2 mb-1">
              <h2 className="text-2xl font-black text-slate-900 tracking-tighter">BANKNIFTY</h2>
              <span className="text-[9px] bg-slate-100 text-slate-500 px-1.5 py-0.5 rounded border border-slate-200 font-bold uppercase tracking-widest">
                Cash Index
              </span>
            </div>
            <div className="h-10 w-36 bg-slate-100 rounded animate-pulse mt-2" />
          </div>
          <div className="p-4 rounded-xl bg-slate-100 animate-pulse">
            <Activity size={24} className="text-slate-300" />
          </div>
        </div>
        <div className="grid grid-cols-2 md:grid-cols-3 gap-y-8 gap-x-4 relative z-10">
          {[...Array(5)].map((_, i) => (
            <div key={i} className="space-y-2">
              <div className="h-3 w-16 bg-slate-100 rounded animate-pulse" />
              <div className="h-6 w-20 bg-slate-100 rounded animate-pulse" />
            </div>
          ))}
        </div>
        <div className="mt-8 pt-4 border-t border-slate-200">
          <div className="h-6 w-48 bg-slate-100 rounded animate-pulse mb-4" />
          <div className="text-slate-500 text-center py-8">Loading BankNifty Option Chain...</div>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-6 shadow-sm overflow-hidden relative group">
      <div className="flex justify-between items-start mb-8 relative z-10">
        <div>
          <div className="mb-3 flex items-center gap-3">
            <StatusBadge />
            <div className="flex items-center gap-1">
              <ConnectionIcon />
              <LatencyBadge />
            </div>
          </div>
          <div className="flex items-center gap-2 mb-1">
            <h2 className="text-2xl font-black text-slate-900 tracking-tighter">BANKNIFTY</h2>
            <span className="text-[9px] bg-slate-100 text-slate-500 px-1.5 py-0.5 rounded border border-slate-200 font-bold uppercase tracking-widest">
              Cash Index
            </span>
          </div>
          <p className="text-4xl font-bold text-slate-900 font-mono tracking-tight">
            {hasData && spot
              ? Number(spot).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })
              : '---'}
          </p>
        </div>
        <div className={`p-4 rounded-xl ${styles.bg} ${styles.color} border border-white/5 shadow-inner transition-transform duration-300 group-hover:rotate-3`}>
          {styles.icon}
        </div>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-3 gap-y-8 gap-x-4 relative z-10">
        <div className="space-y-1">
          <p className="text-[10px] text-slate-500 font-bold uppercase tracking-widest flex items-center gap-1.5">
            <BarChart3 size={12} className="text-indigo-500" /> PCR
          </p>
          <p className="text-xl font-bold text-slate-700">{pcr ? pcr.toFixed(2) : '--'}</p>
        </div>

        <div className="space-y-1">
          <p className="text-[10px] text-slate-500 font-bold uppercase tracking-widest flex items-center gap-1.5">
            <Shield size={12} className="text-blue-500" /> Max Pain
          </p>
          <p className="text-xl font-bold text-slate-700 font-mono">{max_pain || '--'}</p>
        </div>

        <div className="space-y-1">
          <p className="text-[10px] text-slate-500 font-bold uppercase tracking-widest flex items-center gap-1.5">
            <Zap size={12} className="text-amber-500" /> Sentiment
          </p>
          <p className={`text-xl font-bold ${styles.color}`}>{sentiment}</p>
        </div>

        <div className="space-y-1">
          <p className="text-[10px] text-slate-500 font-bold uppercase tracking-widest flex items-center gap-1.5">
            <Activity size={12} className="text-emerald-500" /> Market Regime
          </p>
          <div className="flex items-baseline gap-2">
            <p className="text-xl font-bold text-emerald-400">{regime}</p>
            {regime_confidence && (
              <span className="text-[9px] text-slate-400 font-mono">({regime_confidence}%)</span>
            )}
          </div>
        </div>

        <div className="space-y-1">
          <p className="text-[10px] text-slate-500 font-bold uppercase tracking-widest flex items-center gap-1.5">
            <Zap size={12} className="text-amber-400" /> ATM Strike
          </p>
          <p className="text-xl font-bold text-amber-400 font-mono">{atm}</p>
        </div>
      </div>

      <div className="mt-8 pt-4 border-t border-slate-200">
        <div className="flex justify-between items-center mb-4">
          <h3 className="text-lg font-bold text-slate-900 flex items-center gap-2">
            <CalendarDays size={18} className="text-slate-400" /> BANKNIFTY Option Chain
          </h3>
          <div className="relative">
            <select
              value={selectedBankNiftyExpiry}
              onChange={(e) => setSelectedBankNiftyExpiry(e.target.value)}
              className="block appearance-none bg-white border border-slate-200 text-slate-700 py-2 px-3 pr-8 rounded-lg leading-tight focus:outline-none focus:border-emerald-500 text-sm"
            >
              {bankNiftyExpiries.map((expiry) => (
                <option key={expiry} value={expiry}>
                  {new Date(expiry).toLocaleDateString('en-IN', { day: '2-digit', month: 'short' })}
                </option>
              ))}
            </select>
          </div>
        </div>
        {optionChainData && optionChainData.chain ? (
          <OptionChainTable title="" data={optionChainData.chain} atm={optionChainData.atm} />
        ) : (
          <div className="text-slate-500 text-center py-8">Loading BankNifty Option Chain...</div>
        )}
      </div>

      <div className="mt-8 pt-4 border-t border-slate-800/50 flex items-center justify-between">
        <span className="text-[9px] text-slate-600 font-mono uppercase tracking-widest">Anomaly Detection: Active</span>
        <div className="flex items-center gap-2">
          <div className="h-1.5 w-1.5 bg-emerald-500 rounded-full animate-pulse" />
          <span className="text-[9px] text-emerald-500 font-bold uppercase">{regime}</span>
        </div>
      </div>
    </div>
  );
};

export default BankNiftyCard;
