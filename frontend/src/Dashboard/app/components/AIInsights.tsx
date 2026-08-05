import React from 'react';

const insights = [
  { id: 'ins-1', text: 'Highest opportunity quality in BANKING sector' },
  { id: 'ins-2', text: 'NIFTY options showing strong momentum buildup' },
  { id: 'ins-3', text: 'PCR indicates bullish sentiment across indices' },
  { id: 'ins-4', text: 'Gamma exposure increasing near 24,500 strike' },
];

export default function AiInsightsPanel() {
  return (
    <div className="section-card p-3 flex flex-col gap-2">
      {/* Header */}
      <div className="flex items-center gap-2">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="var(--purple)" strokeWidth="1.8">
          <path d="M9.5 2A2.5 2.5 0 0 1 12 4.5v15a2.5 2.5 0 0 1-4.96-.46 2.5 2.5 0 0 1-2.96-3.08 3 3 0 0 1-.34-5.58 2.5 2.5 0 0 1 1.32-4.24 2.5 2.5 0 0 1 4.44-1.14Z" />
          <path d="M14.5 2A2.5 2.5 0 0 0 12 4.5v15a2.5 2.5 0 0 0 4.96-.46 2.5 2.5 0 0 0 2.96-3.08 3 3 0 0 0 .34-5.58 2.5 2.5 0 0 0-1.32-4.24 2.5 2.5 0 0 0-4.44-1.14Z" />
        </svg>
        <span className="text-xs font-700 text-foreground tracking-wide uppercase">
          AI Insights
        </span>
        <div className="live-badge ml-auto">
          <span className="pulse-dot inline-block w-[5px] h-[5px] rounded-full bg-live-green" />
          LIVE
        </div>
      </div>
      {/* Insight bullets */}
      <div className="space-y-1.5">
        {insights?.map((ins) => (
          <div key={ins?.id} className="flex items-start gap-2">
            <svg
              className="flex-shrink-0 mt-0.5"
              width="10"
              height="10"
              viewBox="0 0 12 12"
              fill="none"
            >
              <circle cx="6" cy="6" r="2" fill="var(--purple)" />
            </svg>
            <span className="text-xs text-foreground leading-snug">{ins?.text}</span>
          </div>
        ))}
      </div>
      {/* View all link */}
      <div className="pt-1 border-t border-border">
        <button className="text-xs text-primary font-500 hover:text-primary/80 transition-colors flex items-center gap-1">
          View All Insights
          <svg width="10" height="10" viewBox="0 0 12 12" fill="none" stroke="currentColor" strokeWidth="1.8">
            <path d="M2 6h8M6 2l4 4-4 4" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </button>
      </div>
    </div>
  );
}
