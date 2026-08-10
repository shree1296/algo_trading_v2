import React, { memo } from 'react'
import { LeftContextPanel } from './LeftContextPanel'
import { PipelineStatus } from './PipelineStatus'
import { KeyObjectives } from './KeyObjectives'
import { StatsRow } from './StatsRow'
import { CapitalStatus } from './CapitalStatus'
import { AiInsightsPanel } from './AiInsightsPanel'
import { RealTimeHealthPanel } from './RealTimeHealthPanel'
import { SessionInfoPanel } from './SessionInfoPanel'
import { Icon } from './Icon'

export const TradingObjectiveSection: React.FC = memo(() => {
  return (
    <section className="hero" aria-label="Romala live AI trading" data-testid="trading-objective-section">
      <header className="hero-header">
        <h2 className="hero-title">
          <span className="hero-title-mark" aria-hidden="true"><Icon name="target" size={18} strokeWidth={2.2} /></span>
          AI DECISION PIPELINE
        </h2>
        <span className="hero-live" data-testid="hero-live-badge">
          <span className="live-dot" aria-hidden="true" /> LIVE
        </span>
      </header>

      <div className="hero-top">
        <LeftContextPanel />
        <div className="hero-pipeline-wrap">
          <h3 className="panel-eyebrow">LIVE DECISION PIPELINE</h3>
          <PipelineStatus />
        </div>
        <KeyObjectives />
      </div>

      <StatsRow />

      <div className="hero-bottom">
        <CapitalStatus />
        <AiInsightsPanel />
        <RealTimeHealthPanel />
        <SessionInfoPanel />
      </div>
    </section>
  )
})
TradingObjectiveSection.displayName = 'TradingObjectiveSection'
