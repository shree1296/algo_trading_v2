import React from 'react';
import CapitalProgressBar from '@/app/components/CapitalProgressBar';

const capitalRows = [
  { id: 'cap-avail', label: 'AVAILABLE CAPITAL', value: '₹2,40,000', color: 'text-foreground' },
  { id: 'cap-alloc', label: 'ALLOCATED CAPITAL', value: '₹85,000', color: 'text-foreground' },
  { id: 'cap-reserved', label: 'RESERVED CAPITAL', value: '₹30,000', color: 'text-foreground' },
];

export default function CapitalStatusPanel() {
  return (
    <div className="section-card p-3 flex flex-col gap-2">
      {/* Header */}
      <div className="flex items-center gap-2">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="var(--positive)" strokeWidth="1.8">
          <circle cx="12" cy="12" r="10" />
          <path d="M12 8v4l3 3" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
        <span className="text-xs font-700 text-foreground tracking-wide uppercase">
          Capital Status
        </span>
      </div>
      {/* Capital rows */}
      <div className="space-y-1.5">
        {capitalRows?.map((row) => (
          <div key={row?.id} className="flex items-center justify-between">
            <span className="text-2xs text-muted-foreground tracking-wide uppercase font-500">
              {row?.label}
            </span>
            <span className={`text-xs font-700 font-mono-nums ${row?.color}`}>
              {row?.value}
            </span>
          </div>
        ))}
      </div>
      {/* Risk Budget */}
      <div className="space-y-1 pt-1 border-t border-border">
        <div className="flex items-center justify-between">
          <span className="text-2xs text-muted-foreground tracking-wide uppercase font-500">
            RISK BUDGET USED
          </span>
          <span className="text-xs font-700 text-live-green font-mono-nums">18%</span>
        </div>
        <CapitalProgressBar value={18} />
      </div>
    </div>
  );
}
