import React, { memo } from 'react'
import { useDashboardContext } from '../providers/DashboardDataProvider'
import { Icon } from './Icon'

export const PipelineStatus: React.FC = memo(() => {
  const { data } = useDashboardContext()
  return (
    <div className="pipeline" data-testid="pipeline-status" role="list" aria-label="AI pipeline status">
      {data.pipeline.map((stage, i) => (
        <React.Fragment key={stage.id}>
          <div className="pipeline-stage" role="listitem" data-tone={stage.tone} data-testid={`pipeline-${stage.id}`}>
            <span className="stage-node" data-tone={stage.tone}>
              <Icon name={stage.icon} size={18} strokeWidth={2} />
              <span className={`stage-check ${stage.done ? 'is-done' : 'is-pending'}`} aria-hidden="true">
                <Icon name={stage.done ? 'check' : 'circle'} size={9} strokeWidth={3} />
              </span>
            </span>
            <span className="stage-title">{stage.title}</span>
            <span className="stage-primary" data-tone={stage.tone}>{stage.primaryValue}</span>
            <span className="stage-secondary">{stage.secondaryValue}</span>
            <span className="stage-action" data-tone={stage.tone}>{stage.action}</span>
            <span className="stage-count">{stage.count}</span>
            <span className="stage-unit">{stage.unit}</span>
          </div>
          {i < data.pipeline.length - 1 && (
            <span className="pipeline-arrow" aria-hidden="true"><Icon name="arrow-right" size={14} /></span>
          )}
        </React.Fragment>
      ))}
    </div>
  )
})
PipelineStatus.displayName = 'PipelineStatus'
