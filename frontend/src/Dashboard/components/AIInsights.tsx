import React, { memo } from 'react'
import type { TopReasoningItem } from '../types/dashboard.types'

interface AIInsightsProps {
  /** Backend-owned Top AI Reasoning list (max 5, backend order). */
  insights?: never
  /** Backend-owned Top AI Reasoning list (max 5, backend order). */
  reasoning: TopReasoningItem[]
}

/**
 * Top AI Reasoning (Section 3C) — renders the backend's final ordered reason
 * list. The frontend never assembles or sorts reasons; it only maps the
 * backend-supplied polarity to a positive (✔) or warning (⚠) icon. When the
 * backend returns no reasons, it renders N/A.
 */
export const AIInsights: React.FC<AIInsightsProps> = memo(({ reasoning }) => {
  if (!reasoning || reasoning.length === 0) {
    return (
      <div className="insight-empty" data-testid="ai-insights-empty">
        N/A
      </div>
    )
  }

  return (
    <ul className="insight-list" data-testid="ai-insights">
      {reasoning.map((r) => (
        <li className="insight-item" key={r.id} data-tone={r.polarity === 'warning' ? 'warning' : 'positive'}>
          <span className="insight-caret" aria-hidden="true">
            {r.polarity === 'warning' ? '⚠' : '✔'}
          </span>
          <span className="insight-text">{r.text}</span>
        </li>
      ))}
    </ul>
  )
})
AIInsights.displayName = 'AIInsights'
