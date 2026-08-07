import React, { memo } from 'react'
import { useDashboardContext } from '../providers/DashboardDataProvider'
import { Icon } from './Icon'

export const KeyObjectives: React.FC = memo(() => {
  const { data } = useDashboardContext()
  return (
    <div className="key-objectives" data-testid="key-objectives">
      <h3 className="panel-eyebrow">KEY OBJECTIVES</h3>
      <ul className="objective-list">
        {data.objectives.map((o) => (
          <li key={o} className="objective-item">
            <span className="objective-check" aria-hidden="true"><Icon name="check" size={12} strokeWidth={3} /></span>
            <span>{o}</span>
          </li>
        ))}
      </ul>
    </div>
  )
})
KeyObjectives.displayName = 'KeyObjectives'
