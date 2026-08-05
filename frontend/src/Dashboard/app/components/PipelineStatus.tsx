import React from 'react';

const stages = [
  {
    id: 'stage-scanner',
    label: 'SCANNER',
    status: 'Scanning',
    count: '2,841',
    unit: 'Symbols',
    icon: (
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6">
        <circle cx="11" cy="11" r="8" />
        <path d="M21 21l-4.35-4.35" strokeLinecap="round" />
        <path d="M11 8v3l2 2" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    ),
    active: true,
  },
  {
    id: 'stage-prob',
    label: 'PROBABILITY',
    status: 'Evaluated',
    count: '184',
    unit: 'Candidates',
    icon: (
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6">
        <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" />
        <line x1="12" y1="9" x2="12" y2="13" strokeLinecap="round" />
        <line x1="12" y1="17" x2="12.01" y2="17" strokeLinecap="round" />
      </svg>
    ),
    active: true,
  },
  {
    id: 'stage-brain',
    label: 'BRAIN AI',
    status: 'Approved',
    count: '28',
    unit: 'Opportunities',
    icon: (
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6">
        <path d="M9.5 2A2.5 2.5 0 0 1 12 4.5v15a2.5 2.5 0 0 1-4.96-.46 2.5 2.5 0 0 1-2.96-3.08 3 3 0 0 1-.34-5.58 2.5 2.5 0 0 1 1.32-4.24 2.5 2.5 0 0 1 4.44-1.14Z" />
        <path d="M14.5 2A2.5 2.5 0 0 0 12 4.5v15a2.5 2.5 0 0 0 4.96-.46 2.5 2.5 0 0 0 2.96-3.08 3 3 0 0 0 .34-5.58 2.5 2.5 0 0 0-1.32-4.24 2.5 2.5 0 0 0-4.44-1.14Z" />
      </svg>
    ),
    active: true,
  },
  {
    id: 'stage-risk',
    label: 'RISK ENGINE',
    status: 'Approved',
    count: '12',
    unit: 'Opportunities',
    icon: (
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6">
        <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
        <path d="M9 12l2 2 4-4" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    ),
    active: true,
  },
  {
    id: 'stage-capital',
    label: 'CAPITAL ALLOC.',
    status: 'Allocated',
    count: '4',
    unit: 'Opportunities',
    icon: (
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6">
        <circle cx="12" cy="12" r="10" />
        <path d="M12 6v6l4 2" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    ),
    active: true,
  },
  {
    id: 'stage-exec',
    label: 'EXECUTION',
    status: 'Orders',
    count: '2',
    unit: 'Pending',
    icon: (
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6">
        <path d="M22 2L11 13" strokeLinecap="round" strokeLinejoin="round" />
        <path d="M22 2L15 22 11 13 2 9l20-7z" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    ),
    active: false,
    warning: true,
  },
];

export default function PipelineStatus() {
  return (
<div className="px-3 py-1.5">
      <div className="text-2xs text-muted-foreground tracking-widest uppercase font-600 mb-1 leading-tight">
        Pipeline Status
      </div>
      {/* Stage flow — horizontal scroll on small screens */}
      <div className="flex items-start justify-between gap-2 overflow-x-auto scrollbar-thin pb-0.5">
        {stages?.map((stage, idx) => (
          <React.Fragment key={stage?.id}>
            <div className="flex flex-col items-center min-w-[72px] max-w-[96px]">
              {/* Circle icon */}
              <div
                className={`
                  w-8 h-8 rounded-full flex items-center justify-center border-2 relative
                  ${stage?.warning
                    ? 'border-orange-accent text-orange-accent bg-orange-accent/10' :'border-primary text-primary bg-primary/10'
                  }
                `}
              >
                {stage?.icon}
                {/* Checkmark overlay */}
                {stage?.active && !stage?.warning && (
                  <span className="absolute -bottom-1 -right-1 w-3 h-3 rounded-full bg-primary flex items-center justify-center">
                    <svg width="8" height="8" viewBox="0 0 12 12" fill="none" stroke="var(--primary-foreground)" strokeWidth="2.5">
                      <polyline points="2,6 5,9 10,3" strokeLinecap="round" strokeLinejoin="round" />
                    </svg>
                  </span>
                )}
                {stage?.warning && (
                  <span className="absolute -bottom-1 -right-1 w-3 h-3 rounded-full bg-orange-accent flex items-center justify-center">
                    <svg width="8" height="8" viewBox="0 0 12 12" fill="none" stroke="white" strokeWidth="2.5">
                      <line x1="6" y1="2" x2="6" y2="7" strokeLinecap="round" />
                      <circle cx="6" cy="9.5" r="0.5" fill="white" />
                    </svg>
                  </span>
                )}
              </div>

{/* Label */}
              <span className={`text-2xs font-700 mt-1 text-center tracking-wide leading-tight ${stage?.warning ? 'text-orange-accent' : 'text-primary'}`}>
                {stage?.label}
              </span>
              <span className="text-2xs text-muted-foreground text-center leading-tight">{stage?.status}</span>
              <span className={`text-xs font-700 font-mono-nums leading-none ${stage?.warning ? 'text-orange-accent' : 'text-foreground'}`}>
                {stage?.count}
              </span>
              <span className="text-2xs text-muted-foreground text-center leading-tight">{stage?.unit}</span>
            </div>

            {/* Arrow connector */}
            {idx < stages?.length - 1 && (
              <div className="flex items-center pt-3 flex-shrink-0">
                <svg width="13" height="8" viewBox="0 0 20 12" fill="none">
                  <path d="M0 6h16M12 2l4 4-4 4" stroke="var(--primary)" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              </div>
            )}
          </React.Fragment>
        ))}
      </div>
    </div>
  );
}