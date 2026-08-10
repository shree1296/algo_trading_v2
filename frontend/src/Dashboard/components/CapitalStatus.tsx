import React, { memo } from 'react'
import { useDashboardContext } from '../providers/DashboardDataProvider'
import { CapitalProgressBar } from './CapitalProgressBar'
import { Icon } from './Icon'

export const CapitalStatus: React.FC = memo(() => {
  const { data } = useDashboardContext()
  const c = data.capital
  return (
    <div className="hero-panel" data-testid="capital-status">
      <h3 className="panel-title" data-tone="positive">
        <Icon name="dollar-sign" size={14} /> CAPITAL STATUS
      </h3>
      <dl className="capital-list">
        <div className="capital-row"><dt>Available Capital</dt><dd>{c.available}</dd></div>
        <div className="capital-row"><dt>Allocated Capital</dt><dd>{c.allocated}</dd></div>
        <div className="capital-row"><dt>Reserved Capital</dt><dd>{c.reserved}</dd></div>
        <div className="capital-row"><dt>Risk Budget Used</dt><dd data-tone="positive">{c.riskBudgetUsedPct}%</dd></div>
        {/* Section 3B: Capital Efficiency — Layer 19 CapitalEngine output only.
            Shows N/A when calculationStatus !== SUCCESS or value absent. */}
        <div className="capital-row" data-testid="capital-efficiency">
          <dt>Capital Efficiency</dt>
          <dd data-tone="positive">{c.efficiency}</dd>
        </div>
      </dl>
      <CapitalProgressBar value={c.riskBudgetUsedPct} tone="positive" />
    </div>
  )
})
CapitalStatus.displayName = 'CapitalStatus'
