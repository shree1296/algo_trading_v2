import React, { memo } from 'react'
import { useDashboardContext } from '../providers/DashboardDataProvider'
import { Icon } from './Icon'
import type { HealthChannel } from '../types/dashboard.types'

const RuntimeHealth: React.FC<{ channels: HealthChannel[] }> = memo(({ channels }) => {
  return (
    <ul className="health-list" data-testid="runtime-health">
      {channels.map((h) => (
        <li className="health-row" key={h.id}>
          <span className="health-label">{h.label}</span>
          <span className="health-state" data-state={h.state}>
            <span className="live-dot" aria-hidden="true" /> {h.state}
          </span>
          <span className="health-latency">{h.state === 'LIVE' ? `${h.latencyMs}ms` : '—'}</span>
        </li>
      ))}
    </ul>
  )
})
RuntimeHealth.displayName = 'RuntimeHealth'

export const RealTimeHealthPanel: React.FC = memo(() => {
  const { data } = useDashboardContext()
  return (
    <div className="hero-panel" data-testid="realtime-health-panel">
      <h3 className="panel-title" data-tone="positive">
        <Icon name="heart-pulse" size={14} /> REAL-TIME HEALTH
      </h3>
      <RuntimeHealth channels={data.health} />
    </div>
  )
})
RealTimeHealthPanel.displayName = 'RealTimeHealthPanel'
