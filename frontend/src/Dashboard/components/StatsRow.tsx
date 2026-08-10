import React, { memo } from 'react'
import { useDashboardContext } from '../providers/DashboardDataProvider'
import { MiniSparkline } from './MiniSparkline'

const NA = 'N/A'

export const StatsRow: React.FC = memo(() => {
  const { data } = useDashboardContext()
  return (
    <section className="stats-row" aria-label="Runtime statistics" data-testid="stats-row">
      {data.stats.map((s) => {
        // Section 3A: the Decision Trace card additionally shows the backend
        // coveragePercent (never derived by the frontend).
        const isDecisionTrace = s.id === 's3'
        return (
          <article className="stat-card" key={s.id} data-tone={s.tone} data-testid={`stat-${s.id}`}>
            <header className="stat-head">
              <span className="stat-label">{s.label}</span>
              {s.window && <span className="stat-window">({s.window})</span>}
            </header>
            <div className="stat-body">
              <span className="stat-value">{s.value}</span>
              <MiniSparkline data={s.spark} tone={s.tone} />
            </div>
            {isDecisionTrace && (
              <footer className="stat-sub" data-testid="stat-s3-coverage">
                {s.value === NA ? NA : `${data.decisionTrace.coverage} Tracked`}
              </footer>
            )}
          </article>
        )
      })}
    </section>
  )
})
StatsRow.displayName = 'StatsRow'
