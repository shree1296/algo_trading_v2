'use client';

import React, { useEffect, useRef } from 'react';

type CapitalProgressBarProps = {
  value: number; // 0-100
};

export default function CapitalProgressBar({ value }: CapitalProgressBarProps) {
  const barRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (barRef.current) {
      barRef.current.style.width = `${value}%`;
    }
  }, [value]);

  return (
    <div className="w-full h-[5px] bg-muted rounded-full overflow-hidden">
      <div
        ref={barRef}
        className="h-full rounded-full transition-all duration-1000 ease-out"
        style={{
          width: '0%',
          background: 'linear-gradient(90deg, var(--positive) 0%, #22c55e 100%)',
        }}
      />
    </div>
  );
}