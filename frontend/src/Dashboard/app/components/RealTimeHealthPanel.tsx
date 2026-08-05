import React from 'react';

const healthItems = [
  { id: 'health-mdf', label: 'Market Data Feed', latency: '28ms' },
  { id: 'health-eb', label: 'Event Bus', latency: '12ms' },
  { id: 'health-ai', label: 'AI Models', latency: '34ms' },
  { id: 'health-broker', label: 'Broker Connection', latency: '22ms' },
];

export default function RealTimeHealthPanel() {
  return (
    <div className="section-card p-3 flex flex-col gap-2">
      {/* Header */}
      <div className="flex items-center gap-2">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="var(--positive)" strokeWidth="1.8">
          <polyline points="22,12 18,12 15,21 9,3 6,12 2,12" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
        <span className="text-xs font-700 text-foreground tracking-wide uppercase">
          Real-Time Health
        </span>
      </div>
      {/* Health rows */}
      <div className="space-y-0">
        {healthItems?.map((item) => (
          <div key={item?.id} className="health-row">
            <span className="text-xs text-foreground">{item?.label}</span>
            <div className="flex items-center gap-2">
              <div className="live-badge">
                <span className="pulse-dot inline-block w-[5px] h-[5px] rounded-full bg-live-green" />
                LIVE
              </div>
              <span className="text-xs text-muted-foreground font-mono-nums w-[36px] text-right">
                {item?.latency}
              </span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
