import React from 'react';
import LeftContextPanel from '@/app/components/LeftContextPanel';
import PipelineStatus from '@/app/components/PipelineStatus';
import KeyObjectives from '@/app/components/KeyObjectives';

export default function TradingObjectiveSection() {
  return (
    <div className="section-card overflow-hidden">
      {/* Section Header — the single production hero title */}
      <div className="flex items-center gap-2 px-3 py-1.5 border-b border-border">
        <div className="flex items-center gap-2">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="var(--primary)" strokeWidth="1.8">
            <circle cx="12" cy="12" r="3" />
            <path d="M12 2v3M12 19v3M2 12h3M19 12h3" strokeLinecap="round" />
            <path d="M4.93 4.93l2.12 2.12M16.95 16.95l2.12 2.12M4.93 19.07l2.12-2.12M16.95 7.05l2.12-2.12" strokeLinecap="round" />
          </svg>
          <span className="text-sm font-700 text-foreground tracking-wide uppercase">
            Romala&apos;s Live AI Trading
          </span>
        </div>
        <div className="live-badge">
          <span className="pulse-dot inline-block w-[5px] h-[5px] rounded-full bg-live-green" />
          LIVE
        </div>
      </div>

      {/* Three-panel body */}
      <div className="grid grid-cols-1 lg:grid-cols-[270px_1fr_250px] xl:grid-cols-[285px_1fr_265px] divide-y lg:divide-y-0 lg:divide-x divide-border">
        <LeftContextPanel />
        <PipelineStatus />
        <KeyObjectives />
      </div>
    </div>
  );
}
