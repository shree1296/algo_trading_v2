import React, { memo } from 'react'
import { useDashboardContext } from '../providers/DashboardDataProvider'
import { SessionClock } from './SessionClock'
import { Icon } from './Icon'

export const SessionInfoPanel: React.FC = memo(() => {
  const { data } = useDashboardContext()
  const s = data.session
  const isOpen = s.marketStatus === 'OPEN' || s.marketStatus === 'LIVE'
  return (
    <div className="hero-panel" data-testid="session-info-panel">
      <h3 className="panel-title" data-tone="primary">
        <Icon name="calendar-clock" size={14} /> SESSION INFO
      </h3>
      <dl className="session-list" data-testid="session-info">
        <div className="session-row">
          <dt>Market Status</dt>
          <dd><span className="session-badge" data-state={s.marketStatus}>{s.marketStatus}</span></dd>
        </div>
        <div className="session-row">
          <dt>Session Time</dt>
          <dd className="mono"><SessionClock /></dd>
        </div>
        <div className="session-row"><dt>Feed Status</dt><dd className="mono">{isOpen ? 'LIVE' : '—'}</dd></div>
        <div className="session-row"><dt>Last Updated</dt><dd className="mono">{s.lastUpdated}</dd></div>
      </dl>
    </div>
  )
})
SessionInfoPanel.displayName = 'SessionInfoPanel'
