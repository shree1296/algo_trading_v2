'use client';
import React, { useState } from 'react';

interface Opportunity {
  rank: number;
  rankChange: number;
  symbol: string;
  exchange: string;
  type: 'STOCK' | 'INDEX OPTION' | 'FUTURES' | 'ETF';
  direction: 'BUY' | 'SELL';
  strategy: string;
  strategyTag: string;
  score: number;
  probability: number;
  probLabel: string;
  ev: number;
  capitalReq: number;
  qty: number;
  status: 'ALLOCATED' | 'RISK APPROVED' | 'WAITING CAPITAL' | 'WATCHLIST';
  updatedTime: string;
  updatedAgo: string;
  starred: boolean;
}

const opportunities: Opportunity[] = [
  { rank: 1, rankChange: 2, symbol: 'RELIANCE', exchange: 'NSE', type: 'STOCK', direction: 'BUY', strategy: 'EMA + RSI', strategyTag: 'Momentum', score: 97, probability: 94, probLabel: 'High', ev: 3.42, capitalReq: 30000, qty: 15, status: 'ALLOCATED', updatedTime: '09:24:15', updatedAgo: '2s ago', starred: false },
  { rank: 2, rankChange: 1, symbol: 'NIFTY 25 MAY 25000 CE', exchange: 'NFO', type: 'INDEX OPTION', direction: 'BUY', strategy: 'PCR + Breakout', strategyTag: 'Options Flow', score: 96, probability: 93, probLabel: 'Very High', ev: 5.12, capitalReq: 25000, qty: 50, status: 'RISK APPROVED', updatedTime: '09:24:10', updatedAgo: '7s ago', starred: false },
  { rank: 3, rankChange: -1, symbol: 'INFY', exchange: 'NSE', type: 'STOCK', direction: 'BUY', strategy: 'Breakout + Vol', strategyTag: 'Momentum', score: 90, probability: 88, probLabel: 'High', ev: 2.81, capitalReq: 20000, qty: 25, status: 'WAITING CAPITAL', updatedTime: '09:23:58', updatedAgo: '19s ago', starred: false },
  { rank: 4, rankChange: 0, symbol: 'BANKNIFTY 25 MAY 49000 PE', exchange: 'NFO', type: 'INDEX OPTION', direction: 'SELL', strategy: 'Gamma + OI', strategyTag: 'Options Flow', score: 88, probability: 86, probLabel: 'High', ev: 3.01, capitalReq: 18000, qty: 40, status: 'RISK APPROVED', updatedTime: '09:23:41', updatedAgo: '36s ago', starred: false },
  { rank: 5, rankChange: 3, symbol: 'TCS', exchange: 'NSE', type: 'STOCK', direction: 'BUY', strategy: 'Trend Following', strategyTag: 'Momentum', score: 84, probability: 83, probLabel: 'Med', ev: 2.21, capitalReq: 15000, qty: 10, status: 'WAITING CAPITAL', updatedTime: '09:23:32', updatedAgo: '45s ago', starred: false },
  { rank: 6, rankChange: -2, symbol: 'HDFCBANK', exchange: 'NSE', type: 'STOCK', direction: 'SELL', strategy: 'Reversal + RSI', strategyTag: 'Reversal', score: 79, probability: 78, probLabel: 'Med', ev: 1.91, capitalReq: 12000, qty: 8, status: 'WATCHLIST', updatedTime: '09:23:15', updatedAgo: '1m ago', starred: false },
  { rank: 7, rankChange: 0, symbol: 'NIFTY 25 MAY 24800 PE', exchange: 'NFO', type: 'INDEX OPTION', direction: 'BUY', strategy: 'Support + PCR', strategyTag: 'Options Flow', score: 76, probability: 76, probLabel: 'Med', ev: 1.72, capitalReq: 10000, qty: 30, status: 'WATCHLIST', updatedTime: '09:23:02', updatedAgo: '1m ago', starred: true },
  { rank: 8, rankChange: 1, symbol: 'LT', exchange: 'NSE', type: 'STOCK', direction: 'BUY', strategy: 'Breakout', strategyTag: 'Momentum', score: 72, probability: 72, probLabel: 'Med', ev: 1.63, capitalReq: 10000, qty: 12, status: 'WATCHLIST', updatedTime: '09:22:55', updatedAgo: '1m ago', starred: false },
];

const typeColors: Record<string, string> = {
  'STOCK': 'bg-[#1a3a2a] text-[#4ade80] border border-[#4ade80]/30',
  'INDEX OPTION': 'bg-[#1a2a3a] text-[#60a5fa] border border-[#60a5fa]/30',
  'FUTURES': 'bg-[#2a1a3a] text-[#c084fc] border border-[#c084fc]/30',
  'ETF': 'bg-[#2a2a1a] text-[#fbbf24] border border-[#fbbf24]/30',
};

const statusColors: Record<string, string> = {
  'ALLOCATED': 'text-[#4ade80]',
  'RISK APPROVED': 'text-[#60a5fa]',
  'WAITING CAPITAL': 'text-[#fbbf24]',
  'WATCHLIST': 'text-[#94a3b8]',
};

const scoreColor = (score: number) => {
  if (score >= 90) return '#4ade80';
  if (score >= 80) return '#a3e635';
  if (score >= 70) return '#fbbf24';
  return '#f87171';
};

function ScoreCircle({ score }: { score: number }) {
  const color = scoreColor(score);
  const r = 16;
  const circ = 2 * Math.PI * r;
  const dash = (score / 100) * circ;
  return (
    <div className="relative w-10 h-10 flex items-center justify-center">
      <svg width="40" height="40" className="absolute inset-0 -rotate-90">
        <circle cx="20" cy="20" r={r} fill="none" stroke="#1e293b" strokeWidth="3" />
        <circle cx="20" cy="20" r={r} fill="none" stroke={color} strokeWidth="3"
          strokeDasharray={`${dash} ${circ}`} strokeLinecap="round" />
      </svg>
      <span className="text-[11px] font-bold relative z-10" style={{ color }}>{score}</span>
    </div>
  );
}

function ScoreBar({ value, max = 100, color = '#4ade80' }: { value: number; max?: number; color?: string }) {
  return (
    <div className="flex items-center gap-2">
      <div className="flex-1 h-1.5 bg-[#1e293b] rounded-full overflow-hidden">
        <div className="h-full rounded-full" style={{ width: `${(value / max) * 100}%`, backgroundColor: color }} />
      </div>
      <span className="text-xs text-[#94a3b8] w-12 text-right">{value}/{max}</span>
    </div>
  );
}

// Simple candlestick-style price chart using SVG
function PriceChart() {
  const candles = [
    { o: 60, h: 70, l: 55, c: 65 }, { o: 65, h: 75, l: 60, c: 70 },
    { o: 70, h: 80, l: 65, c: 68 }, { o: 68, h: 78, l: 63, c: 75 },
    { o: 75, h: 85, l: 70, c: 80 }, { o: 80, h: 90, l: 75, c: 85 },
    { o: 85, h: 95, l: 80, c: 82 }, { o: 82, h: 92, l: 77, c: 88 },
    { o: 88, h: 98, l: 83, c: 95 }, { o: 95, h: 105, l: 90, c: 100 },
    { o: 100, h: 110, l: 95, c: 105 }, { o: 105, h: 115, l: 100, c: 108 },
    { o: 108, h: 118, l: 103, c: 112 }, { o: 112, h: 122, l: 107, c: 118 },
    { o: 118, h: 128, l: 113, c: 115 }, { o: 115, h: 125, l: 110, c: 120 },
  ];
  const w = 280, h = 80;
  const cw = w / candles.length;
  const minV = 50, maxV = 135, range = maxV - minV;
  const toY = (v: number) => h - ((v - minV) / range) * h;

  // EMA lines (simplified)
  const ema20Points = candles.map((c, i) => `${i * cw + cw / 2},${toY((c.o + c.c) / 2 + 5)}`).join(' ');
  const ema50Points = candles.map((c, i) => `${i * cw + cw / 2},${toY((c.o + c.c) / 2 - 5)}`).join(' ');

  return (
    <svg width="100%" viewBox={`0 0 ${w} ${h}`} className="overflow-visible">
      {candles.map((c, i) => {
        const x = i * cw + cw / 2;
        const bull = c.c >= c.o;
        const color = bull ? '#4ade80' : '#f87171';
        const bodyTop = toY(Math.max(c.o, c.c));
        const bodyH = Math.max(1, Math.abs(toY(c.o) - toY(c.c)));
        return (
          <g key={i}>
            <line x1={x} y1={toY(c.h)} x2={x} y2={toY(c.l)} stroke={color} strokeWidth="0.8" />
            <rect x={x - cw * 0.3} y={bodyTop} width={cw * 0.6} height={bodyH} fill={color} rx="0.5" />
          </g>
        );
      })}
      <polyline points={ema20Points} fill="none" stroke="#60a5fa" strokeWidth="1.2" strokeDasharray="2,1" />
      <polyline points={ema50Points} fill="none" stroke="#fbbf24" strokeWidth="1.2" strokeDasharray="2,1" />
    </svg>
  );
}

export default function ActiveOpportunityPool() {
  const [selectedRow, setSelectedRow] = useState<Opportunity>(opportunities[0]);
  const [activeTab, setActiveTab] = useState<'OVERVIEW' | 'ANALYSIS' | 'RISK' | 'CAPITAL' | 'HISTORY'>('OVERVIEW');
  const [assetType, setAssetType] = useState('All');
  const [direction, setDirection] = useState('All');
  const [strategy, setStrategy] = useState('All');
  const [regime, setRegime] = useState('All');

  const kpis = [
    { label: 'TOTAL OPPORTUNITIES', value: '16', sub: 'In Pool', icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#60a5fa" strokeWidth="1.6"><circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3" strokeLinecap="round"/><path d="M4.93 4.93l2.12 2.12M16.95 16.95l2.12 2.12M4.93 19.07l2.12-2.12M16.95 7.05l2.12-2.12" strokeLinecap="round"/></svg>
    ), color: '#60a5fa' },
    { label: 'TRADABLE', value: '7', sub: 'Risk Approved', icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#4ade80" strokeWidth="1.6"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/></svg>
    ), color: '#4ade80' },
    { label: 'ALLOCATED', value: '4', sub: 'Capital Reserved', icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#c084fc" strokeWidth="1.6"><path d="M3 3v18h18"/><path d="M7 16l4-4 4 4 4-4" strokeLinecap="round" strokeLinejoin="round"/></svg>
    ), color: '#c084fc' },
    { label: 'ORDERS PENDING', value: '2', sub: 'Awaiting Execution', icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#fbbf24" strokeWidth="1.6"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 3" strokeLinecap="round"/></svg>
    ), color: '#fbbf24' },
    { label: 'SCANNERS ACTIVE', value: '8', sub: 'Running', icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#60a5fa" strokeWidth="1.6"><circle cx="11" cy="11" r="8"/><path d="M21 21l-4.35-4.35" strokeLinecap="round"/></svg>
    ), color: '#60a5fa' },
  ];

  const assetTabs = ['STOCKS', 'STOCK OPTIONS', 'INDEX OPTIONS', 'FUTURES', 'ETF'];

  return (
    <div className="section-card overflow-hidden">
      {/* Section Header */}
      <div className="flex items-center justify-between px-5 py-3 border-b border-border">
        <div className="flex items-center gap-3">
          <span className="text-sm font-700 text-foreground tracking-wide uppercase">Active Opportunity Pool</span>
          <span className="bg-[#1e293b] text-[#60a5fa] text-xs font-bold px-2 py-0.5 rounded">16</span>
          <div className="live-badge">
            <span className="pulse-dot inline-block w-[6px] h-[6px] rounded-full bg-live-green" />
            LIVE
          </div>
          <span className="text-xs text-[#64748b] hidden md:block">Unified view of all AI-identified opportunities competing for capital allocation</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="flex items-center gap-1.5 bg-[#0f172a] border border-[#1e293b] rounded px-3 py-1.5">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#64748b" strokeWidth="2"><circle cx="11" cy="11" r="8"/><path d="M21 21l-4.35-4.35" strokeLinecap="round"/></svg>
            <span className="text-xs text-[#64748b]">Search symbol / strategy...</span>
          </div>
          <button className="flex items-center gap-1.5 bg-[#0f172a] border border-[#1e293b] rounded px-3 py-1.5 text-xs text-[#94a3b8] hover:border-[#334155]">
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><line x1="4" y1="6" x2="20" y2="6"/><line x1="8" y1="12" x2="16" y2="12"/><line x1="12" y1="18" x2="12" y2="18"/></svg>
            Filters
          </button>
          <button className="flex items-center gap-1.5 bg-[#0f172a] border border-[#1e293b] rounded px-3 py-1.5 text-xs text-[#94a3b8] hover:border-[#334155]">
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/></svg>
            Columns
          </button>
        </div>
      </div>

      {/* KPI Cards Row */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 border-b border-border">
        {kpis.map((kpi, i) => (
          <div key={i} className="flex items-center gap-3 px-4 py-3 border-r border-border last:border-r-0">
            <div className="p-1.5 rounded-lg bg-[#0f172a]">{kpi.icon}</div>
            <div>
              <div className="text-[10px] text-[#64748b] uppercase tracking-wider font-600">{kpi.label}</div>
              <div className="text-xl font-800 leading-tight" style={{ color: kpi.color }}>{kpi.value}</div>
              <div className="text-[10px] text-[#64748b]">{kpi.sub}</div>
            </div>
          </div>
        ))}
        {/* Universe Coverage */}
        <div className="flex items-center justify-between px-4 py-3">
          <div>
            <div className="text-[10px] text-[#64748b] uppercase tracking-wider font-600">UNIVERSE COVERAGE</div>
            <div className="text-xl font-800 text-[#4ade80] leading-tight">78%</div>
            <div className="text-[10px] text-[#64748b]">2,148 / 2,750</div>
          </div>
          <svg width="44" height="44" className="-rotate-90">
            <circle cx="22" cy="22" r="18" fill="none" stroke="#1e293b" strokeWidth="3.5" />
            <circle cx="22" cy="22" r="18" fill="none" stroke="#4ade80" strokeWidth="3.5"
              strokeDasharray={`${(78 / 100) * 2 * Math.PI * 18} ${2 * Math.PI * 18}`} strokeLinecap="round" />
          </svg>
        </div>
      </div>

      {/* Filter Bar */}
      <div className="flex flex-wrap items-center gap-3 px-5 py-3 border-b border-border bg-[#080c14]">
        <div className="flex items-center gap-2">
          <span className="text-[10px] text-[#64748b] uppercase tracking-wider">ASSET TYPE</span>
          <select value={assetType} onChange={e => setAssetType(e.target.value)}
            className="bg-[#0f172a] border border-[#1e293b] text-xs text-[#94a3b8] rounded px-2 py-1 outline-none">
            <option>All</option><option>STOCK</option><option>INDEX OPTION</option><option>FUTURES</option><option>ETF</option>
          </select>
        </div>
        <div className="flex items-center gap-1.5 flex-wrap">
          {assetTabs.map(tab => (
            <button key={tab} onClick={() => setAssetType(tab)}
              className={`text-[10px] font-600 px-2.5 py-1 rounded border transition-colors ${assetType === tab ? 'bg-[#1e293b] border-[#334155] text-white' : 'border-[#1e293b] text-[#64748b] hover:border-[#334155]'}`}>
              <span className={`inline-block w-1.5 h-1.5 rounded-full mr-1 ${tab === 'STOCKS' ? 'bg-[#4ade80]' : tab === 'STOCK OPTIONS' ? 'bg-[#60a5fa]' : tab === 'INDEX OPTIONS' ? 'bg-[#fbbf24]' : tab === 'FUTURES' ? 'bg-[#c084fc]' : 'bg-[#22d3ee]'}`} />
              {tab}
            </button>
          ))}
        </div>
        <div className="flex items-center gap-2 ml-auto">
          {[['DIRECTION', direction, setDirection], ['STRATEGY', strategy, setStrategy], ['REGIME', regime, setRegime]].map(([label, val, setter]) => (
            <div key={label as string} className="flex items-center gap-1.5">
              <span className="text-[10px] text-[#64748b] uppercase">{label as string}</span>
              <select value={val as string} onChange={e => (setter as (v: string) => void)(e.target.value)}
                className="bg-[#0f172a] border border-[#1e293b] text-xs text-[#94a3b8] rounded px-2 py-1 outline-none">
                <option>All</option>
              </select>
            </div>
          ))}
          <button className="text-[10px] text-[#60a5fa] border border-[#1e3a5f] rounded px-2.5 py-1 hover:bg-[#1e3a5f]/30">CLEAR ALL</button>
        </div>
      </div>

      {/* Main Content: Table + Detail Panel */}
      <div className="flex divide-x divide-border">
        {/* Table */}
        <div className="flex-1 overflow-x-auto min-w-0">
          <table className="w-full text-xs">
            <thead>
              <tr className="border-b border-border bg-[#080c14]">
                {['RANK', 'SYMBOL ↕', 'TYPE', 'DIRECTION', 'STRATEGY', 'SCORE ↓', 'PROB.', 'EV (₹)', 'CAPITAL REQ.', 'STATUS', 'UPDATED'].map(col => (
                  <th key={col} className="px-3 py-2.5 text-left text-[10px] font-600 text-[#64748b] uppercase tracking-wider whitespace-nowrap">{col}</th>
                ))}
                <th className="px-3 py-2.5 w-6" />
              </tr>
            </thead>
            <tbody>
              {opportunities.map((opp) => {
                const isSelected = selectedRow.rank === opp.rank;
                return (
                  <tr key={opp.rank} onClick={() => setSelectedRow(opp)}
                    className={`border-b border-border cursor-pointer transition-colors ${isSelected ? 'bg-[#0f1e2e]' : 'hover:bg-[#0a1020]'}`}>
                    {/* Rank */}
                    <td className="px-3 py-2.5">
                      <div className="flex items-center gap-1.5">
                        <span className="w-6 h-6 flex items-center justify-center bg-[#1e293b] rounded text-[11px] font-700 text-[#94a3b8]">{opp.rank}</span>
                        {opp.rankChange !== 0 && (
                          <span className={`text-[9px] font-600 ${opp.rankChange > 0 ? 'text-[#4ade80]' : 'text-[#f87171]'}`}>
                            {opp.rankChange > 0 ? '↑' : '↓'}{Math.abs(opp.rankChange)}
                          </span>
                        )}
                      </div>
                    </td>
                    {/* Symbol */}
                    <td className="px-3 py-2.5">
                      <div className="flex items-center gap-1.5">
                        <button onClick={e => e.stopPropagation()} className={`text-[#64748b] hover:text-[#fbbf24] ${opp.starred ? 'text-[#fbbf24]' : ''}`}>
                          <svg width="11" height="11" viewBox="0 0 24 24" fill={opp.starred ? 'currentColor' : 'none'} stroke="currentColor" strokeWidth="2"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>
                        </button>
                        <div>
                          <div className="font-700 text-[#e2e8f0] text-[11px] leading-tight">{opp.symbol}</div>
                          <div className="text-[9px] text-[#64748b]">{opp.exchange}</div>
                        </div>
                      </div>
                    </td>
                    {/* Type */}
                    <td className="px-3 py-2.5">
                      <span className={`text-[9px] font-700 px-1.5 py-0.5 rounded uppercase ${typeColors[opp.type]}`}>{opp.type}</span>
                    </td>
                    {/* Direction */}
                    <td className="px-3 py-2.5">
                      <span className={`font-700 text-[11px] ${opp.direction === 'BUY' ? 'text-[#4ade80]' : 'text-[#f87171]'}`}>
                        {opp.direction} {opp.direction === 'BUY' ? '↑' : '↓'}
                      </span>
                    </td>
                    {/* Strategy */}
                    <td className="px-3 py-2.5">
                      <div className="font-600 text-[#e2e8f0] text-[11px]">{opp.strategy}</div>
                      <div className="text-[9px] text-[#64748b]">{opp.strategyTag}</div>
                    </td>
                    {/* Score */}
                    <td className="px-3 py-2.5">
                      <ScoreCircle score={opp.score} />
                    </td>
                    {/* Probability */}
                    <td className="px-3 py-2.5">
                      <div className="font-700 text-[#e2e8f0] text-[11px]">{opp.probability}%</div>
                      <div className="w-16 h-1 bg-[#1e293b] rounded-full mt-1 overflow-hidden">
                        <div className="h-full rounded-full bg-[#4ade80]" style={{ width: `${opp.probability}%` }} />
                      </div>
                      <div className={`text-[9px] mt-0.5 ${opp.probLabel === 'Very High' || opp.probLabel === 'High' ? 'text-[#4ade80]' : 'text-[#fbbf24]'}`}>{opp.probLabel}</div>
                    </td>
                    {/* EV */}
                    <td className="px-3 py-2.5 font-600 text-[#e2e8f0] text-[11px]">{opp.ev}</td>
                    {/* Capital Req */}
                    <td className="px-3 py-2.5">
                      <div className="font-600 text-[#e2e8f0] text-[11px]">₹{opp.capitalReq.toLocaleString('en-IN')}</div>
                      <div className="text-[9px] text-[#64748b]">Qty: {opp.qty}</div>
                    </td>
                    {/* Status */}
                    <td className="px-3 py-2.5">
                      <span className={`font-700 text-[10px] ${statusColors[opp.status]}`}>{opp.status}</span>
                      {opp.status === 'RISK APPROVED' && <div className="text-[9px] text-[#64748b]">Ready</div>}
                    </td>
                    {/* Updated */}
                    <td className="px-3 py-2.5">
                      <div className="text-[10px] text-[#94a3b8] font-mono">{opp.updatedTime}</div>
                      <div className="text-[9px] text-[#64748b]">{opp.updatedAgo}</div>
                    </td>
                    <td className="px-2 py-2.5">
                      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#64748b" strokeWidth="2"><path d="M9 18l6-6-6-6" strokeLinecap="round" strokeLinejoin="round"/></svg>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          {/* Pagination */}
          <div className="flex items-center justify-between px-5 py-3 border-t border-border bg-[#080c14]">
            <span className="text-xs text-[#64748b]">Showing 1 to 16 of 16 opportunities</span>
            <div className="flex items-center gap-1.5">
              <button className="w-7 h-7 flex items-center justify-center rounded border border-[#1e293b] text-[#64748b] hover:border-[#334155]">
                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M11 17l-5-5 5-5M18 17l-5-5 5-5" strokeLinecap="round" strokeLinejoin="round"/></svg>
              </button>
              <button className="w-7 h-7 flex items-center justify-center rounded border border-[#1e293b] text-[#64748b] hover:border-[#334155]">
                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M15 18l-6-6 6-6" strokeLinecap="round" strokeLinejoin="round"/></svg>
              </button>
              <button className="w-7 h-7 flex items-center justify-center rounded bg-[#1e3a5f] border border-[#3b82f6] text-[#60a5fa] text-xs font-700">1</button>
              <button className="w-7 h-7 flex items-center justify-center rounded border border-[#1e293b] text-[#64748b] hover:border-[#334155]">
                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M9 18l6-6-6-6" strokeLinecap="round" strokeLinejoin="round"/></svg>
              </button>
              <button className="w-7 h-7 flex items-center justify-center rounded border border-[#1e293b] text-[#64748b] hover:border-[#334155]">
                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M13 17l5-5-5-5M6 17l5-5-5-5" strokeLinecap="round" strokeLinejoin="round"/></svg>
              </button>
            </div>
            <div className="flex items-center gap-2">
              <span className="text-xs text-[#64748b]">Rows per page:</span>
              <select className="bg-[#0f172a] border border-[#1e293b] text-xs text-[#94a3b8] rounded px-2 py-1 outline-none">
                <option>25</option><option>50</option><option>100</option>
              </select>
            </div>
          </div>
        </div>

        {/* Right Detail Panel */}
        <div className="w-[340px] xl:w-[380px] flex-shrink-0 flex flex-col bg-[#080c14]">
          {/* Panel Header */}
          <div className="flex items-center justify-between px-4 py-3 border-b border-border">
            <div className="flex items-center gap-2">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="#fbbf24" stroke="#fbbf24" strokeWidth="1"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>
              <div>
                <div className="font-800 text-[#e2e8f0] text-sm leading-tight">{selectedRow.symbol}</div>
                <div className="text-[10px] text-[#64748b]">{selectedRow.exchange} · {selectedRow.type}</div>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <span className={`text-xs font-700 px-2 py-0.5 rounded ${selectedRow.direction === 'BUY' ? 'bg-[#1a3a2a] text-[#4ade80] border border-[#4ade80]/30' : 'bg-[#3a1a1a] text-[#f87171] border border-[#f87171]/30'}`}>{selectedRow.direction}</span>
              <div className="relative w-9 h-9 flex items-center justify-center">
                <svg width="36" height="36" className="absolute inset-0 -rotate-90">
                  <circle cx="18" cy="18" r="14" fill="none" stroke="#1e293b" strokeWidth="2.5" />
                  <circle cx="18" cy="18" r="14" fill="none" stroke={scoreColor(selectedRow.score)} strokeWidth="2.5"
                    strokeDasharray={`${(selectedRow.score / 100) * 2 * Math.PI * 14} ${2 * Math.PI * 14}`} strokeLinecap="round" />
                </svg>
                <span className="text-[11px] font-800 relative z-10" style={{ color: scoreColor(selectedRow.score) }}>{selectedRow.score}</span>
              </div>
              <button className="text-[#64748b] hover:text-[#94a3b8]">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
              </button>
            </div>
          </div>

          {/* Tabs */}
          <div className="flex border-b border-border px-4">
            {(['OVERVIEW', 'ANALYSIS', 'RISK', 'CAPITAL', 'HISTORY'] as const).map(tab => (
              <button key={tab} onClick={() => setActiveTab(tab)}
                className={`text-[10px] font-600 px-3 py-2.5 border-b-2 transition-colors ${activeTab === tab ? 'border-[#60a5fa] text-[#60a5fa]' : 'border-transparent text-[#64748b] hover:text-[#94a3b8]'}`}>
                {tab}
              </button>
            ))}
          </div>

          {/* Panel Body */}
          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            {activeTab === 'OVERVIEW' && (
              <>
                {/* Score Breakdown + Market Context */}
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <div className="text-[10px] font-700 text-[#94a3b8] uppercase mb-2">Score Breakdown</div>
                    <div className="space-y-2">
                      {[['Probability', 94], ['Brain Score', 91], ['Liquidity', 96], ['Trend Strength', 93], ['Risk Reward', 92]].map(([label, val]) => (
                        <div key={label as string}>
                          <div className="text-[10px] text-[#64748b] mb-0.5">{label as string}</div>
                          <ScoreBar value={val as number} color="#4ade80" />
                        </div>
                      ))}
                    </div>
                    <div className="mt-3 pt-3 border-t border-border flex items-center justify-between">
                      <span className="text-[10px] text-[#94a3b8] font-600">Overall Score</span>
                      <span className="font-800 text-[#4ade80]">{selectedRow.score}/100</span>
                    </div>
                  </div>
                  <div>
                    <div className="text-[10px] font-700 text-[#94a3b8] uppercase mb-2">Market Context</div>
                    <div className="space-y-2">
                      {[['Regime', 'TRENDING', '#4ade80'], ['Volatility', 'NORMAL', '#fbbf24'], ['Volume', 'HIGH', '#4ade80'], ['Market Breadth', 'POSITIVE', '#4ade80'], ['Sentiment', 'BULLISH', '#4ade80']].map(([label, val, color]) => (
                        <div key={label as string} className="flex items-center justify-between">
                          <span className="text-[10px] text-[#64748b]">{label as string}</span>
                          <span className="text-[10px] font-700" style={{ color: color as string }}>{val as string}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>

                {/* Price Chart */}
                <div>
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-[10px] font-700 text-[#94a3b8] uppercase">Price Chart (15m)</span>
                    <div className="flex items-center gap-3">
                      <span className="flex items-center gap-1 text-[9px] text-[#60a5fa]"><span className="w-3 h-0.5 bg-[#60a5fa] inline-block" /> EMA20</span>
                      <span className="flex items-center gap-1 text-[9px] text-[#fbbf24]"><span className="w-3 h-0.5 bg-[#fbbf24] inline-block" /> EMA50</span>
                    </div>
                  </div>
                  <div className="bg-[#0a0e1a] rounded-lg p-2 border border-[#1e293b]">
                    <div className="flex justify-between text-[9px] text-[#64748b] mb-1">
                      <span>2,960</span><span>2,940</span><span>2,920</span><span>2,900</span><span>2,880</span>
                    </div>
                    <PriceChart />
                    <div className="flex justify-between text-[9px] text-[#64748b] mt-1">
                      <span>10:00</span><span>12:00</span><span>14:00</span><span>15:30</span>
                    </div>
                  </div>
                </div>

                {/* Key Levels */}
                <div>
                  <div className="text-[10px] font-700 text-[#94a3b8] uppercase mb-2">Key Levels</div>
                  <div className="grid grid-cols-2 gap-x-4 gap-y-1.5">
                    {[
                      ['Support', '2,915.00', '#4ade80'], ['Resistance', '2,975.00', '#f87171'],
                      ['Stop Loss', '2,895.00', '#fbbf24'], ['Target 1', '2,955.00', '#4ade80'],
                      ['Target 2', '2,985.00', '#4ade80'],
                    ].map(([label, val, color]) => (
                      <div key={label as string} className="flex items-center justify-between">
                        <span className="flex items-center gap-1 text-[10px] text-[#64748b]">
                          <span className="w-1.5 h-1.5 rounded-full inline-block" style={{ backgroundColor: color as string }} />
                          {label as string}
                        </span>
                        <span className="text-[10px] font-600 text-[#e2e8f0]">{val as string}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </>
            )}
            {activeTab !== 'OVERVIEW' && (
              <div className="flex items-center justify-center h-32 text-[#64748b] text-xs">
                {activeTab} data for {selectedRow.symbol}
              </div>
            )}
          </div>

          {/* Action Buttons */}
          <div className="grid grid-cols-2 gap-2 p-4 border-t border-border">
            <button className="py-2.5 rounded-lg bg-[#1e3a5f] border border-[#3b82f6] text-[#60a5fa] text-xs font-700 hover:bg-[#1e4a7f] transition-colors">
              VIEW DETAILS
            </button>
            <button className="py-2.5 rounded-lg bg-[#1a3a2a] border border-[#4ade80] text-[#4ade80] text-xs font-700 hover:bg-[#1a4a2a] transition-colors">
              ALLOCATE CAPITAL
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}