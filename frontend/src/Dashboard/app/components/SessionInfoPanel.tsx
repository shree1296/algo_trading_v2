import React from 'react';
import SessionClock from '@/app/components/SessionClock';

const staticRows = [
  { id: 'sess-status', label: 'MARKET STATUS', value: 'OPEN', valueClass: 'text-live-green font-700' },
];

export default function SessionInfoPanel() {
  return (
    <div className="section-card p-3 flex flex-col gap-2">
      {/* Header */}
      <div className="flex items-center gap-2">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="var(--warning)" strokeWidth="1.8">
          <circle cx="12" cy="12" r="10" />
          <polyline points="12,6 12,12 16,14" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
        <span className="text-xs font-700 text-foreground tracking-wide uppercase">
          Session Info
        </span>
      </div>
      {/* Static rows */}
      <div className="space-y-1.5">
        {staticRows?.map((row) => (
          <div key={row?.id} className="flex items-center justify-between">
            <span className="text-2xs text-muted-foreground tracking-wide uppercase font-500">
              {row?.label}
            </span>
            <span className={`text-xs font-mono-nums ${row?.valueClass}`}>{row?.value}</span>
          </div>
        ))}
      </div>
      {/* Dynamic clock rows */}
      <SessionClock />
    </div>
  );
}
