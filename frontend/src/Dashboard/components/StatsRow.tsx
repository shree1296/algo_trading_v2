import React, { memo } from 'react'
import { useDashboardContext } from '../providers/DashboardDataProvider'
import { MiniSparkline } from './MiniSparkline'

export const StatsRow: React.FC = memo(() => {
  const { data } = useDashboardContext()
  return (
    <section className="stats-row" aria-label="Runtime statistics" data-testid="stats-row">
      {data.stats.map((s) => (
        <article className="stat-card" key={s.id} data-tone={s.tone} data-testid={`stat-${s.id}`}>
          <header className="stat-head">
            <span className="stat-label">{s.label}</span>
            {s.window && <span className="stat-window">({s.window})</span>}
          </header>
          <div className="stat-body">
            <span className="stat-value">{s.value}</span>
            <MiniSparkline data={s.spark} tone={s.tone} />
          </div>
        </article>
      ))}
    </section>
  )
})
StatsRow.displayName = 'StatsRow'
