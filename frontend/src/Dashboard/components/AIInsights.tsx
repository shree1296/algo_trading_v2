import React, { memo } from 'react'
import type { AiInsight } from '../types/dashboard.types'

interface AIInsightsProps {
  insights: AiInsight[]
}

export const AIInsights: React.FC<AIInsightsProps> = memo(({ insights }) => {
  return (
    <ul className="insight-list" data-testid="ai-insights">
      {insights.map((i) => (
        <li className="insight-item" key={i.id} data-tone={i.tone}>
          <span className="insight-caret" aria-hidden="true">›</span>
          <span className="insight-text">{i.text}</span>
        </li>
      ))}
    </ul>
  )
})
AIInsights.displayName = 'AIInsights'
