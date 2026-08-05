import React from 'react';

const rows = [
  {
    id: 'ctx-mode',
    label: 'TRADING MODE',
    content: (
      <span className="flex items-center gap-2">
        <span className="live-badge text-2xs py-0.5">LIVE</span>
        <span className="text-muted-foreground text-xs font-mono">(LIVE_TRADING)</span>
      </span>
    ),
  },
  {
    id: 'ctx-obj',
    label: 'CURRENT OBJECTIVE',
    content: (
      <span className="text-primary text-xs font-500 leading-snug">
        Generate highest risk-adjusted opportunities
      </span>
    ),
  },
  {
    id: 'ctx-universe',
    label: 'UNIVERSE',
    content: (
      <span className="text-foreground text-xs leading-snug">
        Stocks · Stock Options · Index Options
      </span>
    ),
  },
  {
    id: 'ctx-regime',
    label: 'MARKET REGIME',
    content: (
      <span className="flex items-center gap-1.5">
        <span className="text-primary text-xs font-700 tracking-wide">TRENDING</span>
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="var(--positive)" strokeWidth="2.5">
          <polyline points="3,17 9,11 13,15 21,7" strokeLinecap="round" strokeLinejoin="round" />
          <polyline points="15,7 21,7 21,13" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </span>
    ),
  },
  {
    id: 'ctx-vol',
    label: 'VOLATILITY REGIME',
    content: (
      <span className="text-yellow-custom text-xs font-700 tracking-wide">NORMAL</span>
    ),
  },
  {
    id: 'ctx-risk',
    label: 'RISK APPETITE',
    content: (
      <span className="text-orange-accent text-xs font-700 tracking-wide">MODERATE</span>
    ),
  },
];

export default function LeftContextPanel() {
  return (
    <div className="px-3 py-1.5 space-y-1">
      {rows?.map((row) => (
        <div key={row?.id} className="flex flex-col gap-0">
          <span className="text-2xs text-muted-foreground tracking-widest uppercase font-600 leading-tight">
            {row?.label}
          </span>
          <div>{row?.content}</div>
        </div>
      ))}
    </div>
  );
}
