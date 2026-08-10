import React, { memo } from 'react'
import { useDashboardContext } from '../providers/DashboardDataProvider'
import { AIInsights } from './AIInsights'
import { Icon } from './Icon'

export const AiInsightsPanel: React.FC = memo(() => {
  const { data } = useDashboardContext()
  return (
    <div className="hero-panel" data-testid="ai-insights-panel">
      {/* Section 3C: "Top AI Reasoning" replaces "AI Insights". */}
      <h3 className="panel-title" data-tone="accent">
        <Icon name="sparkles" size={14} /> TOP AI REASONING
      </h3>
      <AIInsights reasoning={data.topReasoning} />
    </div>
  )
})
AiInsightsPanel.displayName = 'AiInsightsPanel'
