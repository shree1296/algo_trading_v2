import React from 'react';
import MiniSparkline from '@/app/components/MiniSparkline';

const statsData = [
  {
    id: 'stat-scanned',
    label: 'SYMBOLS SCANNED',
    sublabel: '(30M)',
    value: '2,841',
    color: 'teal' as const,
    sparkData: [18, 22, 19, 28, 24, 31, 27, 35, 29, 38],
  },
  {
    id: 'stat-candidates',
    label: 'CANDIDATES FOUND',
    sublabel: '(30M)',
    value: '184',
    color: 'purple' as const,
    sparkData: [12, 8, 15, 11, 18, 14, 20, 16, 22, 18],
  },
  {
    id: 'stat-evaluated',
    label: 'AI EVALUATED',
    sublabel: '(30M)',
    value: '184',
    color: 'purple' as const,
    sparkData: [10, 14, 12, 17, 13, 19, 15, 21, 17, 20],
  },
  {
    id: 'stat-pool',
    label: 'OPPORTUNITIES IN POOL',
    sublabel: '',
    value: '16',
    color: 'orange' as const,
    sparkData: [6, 9, 7, 12, 8, 14, 10, 16, 13, 16],
  },
  {
    id: 'stat-tradable',
    label: 'TRADABLE',
    sublabel: '(OPPORTUNITIES)',
    value: '4',
    color: 'teal' as const,
    sparkData: [2, 3, 2, 4, 3, 5, 3, 4, 3, 4],
  },
  {
    id: 'stat-orders',
    label: 'ORDERS PENDING',
    sublabel: '',
    value: '2',
    color: 'orange' as const,
    sparkData: [1, 2, 1, 3, 2, 4, 2, 3, 2, 2],
  },
  {
    id: 'stat-positions',
    label: 'OPEN POSITIONS',
    sublabel: '',
    value: '2',
    color: 'purple' as const,
    sparkData: [1, 1, 2, 1, 2, 2, 3, 2, 2, 2],
  },
];

const colorMap = {
  teal: '#00d4aa',
  purple: '#8b5cf6',
  orange: '#f97316',
};

export default function StatsRow() {
  return (
    <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-7 gap-2">
      {statsData.map((stat) => (
        <div key={stat.id} className="stat-mini-card flex flex-col gap-0.5">
          <div className="flex flex-col gap-0">
            <span className="text-2xs text-muted-foreground tracking-widest uppercase font-600 leading-tight">
              {stat.label}
            </span>
            {stat.sublabel && (
              <span className="text-2xs text-muted-foreground leading-tight">{stat.sublabel}</span>
            )}
          </div>
          <div className="flex items-end justify-between mt-0.5 gap-2">
            <span className="font-mono-nums font-700 text-lg text-foreground">
              {stat.value}
            </span>
            <div className="flex-shrink-0 w-[52px] h-[20px]">
              <MiniSparkline data={stat.sparkData} color={colorMap[stat.color]} />
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}
