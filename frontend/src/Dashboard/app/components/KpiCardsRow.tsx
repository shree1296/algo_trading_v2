import React from 'react';
import KpiCard from '@/app/components/KpiCard';

const kpiData = [
  {
    id: 'kpi-total-opp',
    label: 'TOTAL OPPORTUNITIES',
    value: '16',
    sub: 'Active in Pool',
    iconType: 'grid' as const,
    color: 'teal' as const,
  },
  {
    id: 'kpi-tradable',
    label: 'TRADABLE',
    value: '4',
    sub: 'Ready for Allocation',
    iconType: 'target' as const,
    color: 'teal' as const,
  },
  {
    id: 'kpi-watchlist',
    label: 'WATCHLIST',
    value: '25',
    sub: 'High Quality',
    iconType: 'star' as const,
    color: 'orange' as const,
  },
  {
    id: 'kpi-confidence',
    label: 'AVG CONFIDENCE',
    value: '87.4%',
    sub: 'Across Opportunities',
    iconType: 'shield' as const,
    color: 'teal' as const,
    large: true,
  },
  {
    id: 'kpi-ev',
    label: 'AVG EV',
    value: '2.48R',
    sub: 'Expected Value',
    iconType: 'chart' as const,
    color: 'purple' as const,
  },
  {
    id: 'kpi-bias',
    label: 'MARKET BIAS',
    value: 'BULLISH',
    sub: 'Trending Regime',
    iconType: 'trend' as const,
    color: 'green' as const,
    valueLarge: true,
  },
  {
    id: 'kpi-strategies',
    label: 'ACTIVE STRATEGIES',
    value: '12',
    sub: 'Running Now',
    iconType: 'brain' as const,
    color: 'purple' as const,
  },
];

export default function KpiCardsRow() {
  return (
    <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-7 gap-2">
      {kpiData.map((kpi) => (
        <KpiCard key={kpi.id} {...kpi} />
      ))}
    </div>
  );
}