import React, { memo } from 'react'
import { useDashboardContext } from '../providers/DashboardDataProvider'
import { AIInsights } from './AIInsights'
import { Icon } from './Icon'

export const AiInsightsPanel: React.FC = memo(() => {
  const { data } = useDashboardContext()
  return (
    <div className="hero-panel" data-testid="ai-insights-panel">
      <h3 className="panel-title" data-tone="accent">
        <Icon name="sparkles" size={14} /> AI INSIGHTS
      </h3>
      <AIInsights insights={data.insights} />
    </div>
  )
})
AiInsightsPanel.displayName = 'AiInsightsPanel'
