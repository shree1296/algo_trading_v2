import React from 'react';

const objectives = [
  { id: 'obj-1', text: 'Maximize risk-adjusted returns' },
  { id: 'obj-2', text: 'Preserve capital & control drawdown' },
  { id: 'obj-3', text: 'Avoid correlated exposures' },
  { id: 'obj-4', text: 'Allocate capital efficiently' },
  { id: 'obj-5', text: 'Trade only high probability setups' },
  { id: 'obj-6', text: 'Learn and improve continuously' },
];

export default function KeyObjectives() {
  return (
    <div className="px-3 py-1.5">
      <div className="text-2xs text-muted-foreground tracking-widest uppercase font-600 mb-1 leading-tight">
        Key Objectives
      </div>
      <div className="space-y-0.5">
        {objectives?.map((obj) => (
          <div key={obj?.id} className="flex items-start gap-2">
            <svg
              className="flex-shrink-0 mt-0.5"
              width="10"
              height="10"
              viewBox="0 0 16 16"
              fill="none"
            >
              <circle cx="8" cy="8" r="7" stroke="var(--positive)" strokeWidth="1.2" fill="rgba(0,212,170,0.08)" />
              <polyline
                points="4.5,8 7,10.5 11.5,5.5"
                stroke="var(--positive)"
                strokeWidth="1.6"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
            <span className="text-xs text-foreground leading-snug">{obj?.text}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
