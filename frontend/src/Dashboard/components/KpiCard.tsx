import React, { memo } from 'react'
import type { KpiCardData } from '../types/dashboard.types'
import { Icon } from './Icon'

interface KpiCardProps {
  data: KpiCardData
}

export const KpiCard: React.FC<KpiCardProps> = memo(({ data }) => {
  return (
    <article className="kpi-card" data-tone={data.tone} data-testid={`kpi-card-${data.id}`} tabIndex={0}>
      <div className="kpi-card-body">
        <span className="kpi-label">{data.label}</span>
        <span className="kpi-value" data-testid={`kpi-value-${data.id}`}>{data.value}</span>
        <span className="kpi-sub">{data.sub}</span>
      </div>
      <span className="kpi-icon" data-tone={data.tone} aria-hidden="true">
        <Icon name={data.icon} size={18} strokeWidth={2} />
      </span>
    </article>
  )
})
KpiCard.displayName = 'KpiCard'
