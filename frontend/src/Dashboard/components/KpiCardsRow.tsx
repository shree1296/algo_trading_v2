import React, { memo } from 'react'
import { KpiCard } from './KpiCard'
import { useDashboardContext } from '../providers/DashboardDataProvider'

export const KpiCardsRow: React.FC = memo(() => {
  const { data } = useDashboardContext()
  return (
    <section className="kpi-row" aria-label="Key performance indicators" data-testid="kpi-row">
      {data.kpis.map((k) => (
        <KpiCard key={k.id} data={k} />
      ))}
    </section>
  )
})
KpiCardsRow.displayName = 'KpiCardsRow'
