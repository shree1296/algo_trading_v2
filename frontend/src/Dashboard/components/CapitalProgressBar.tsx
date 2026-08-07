import React, { memo } from 'react'
import type { Tone } from '../types/dashboard.types'

interface CapitalProgressBarProps {
  value: number
  tone?: Tone
}

export const CapitalProgressBar: React.FC<CapitalProgressBarProps> = memo(({ value, tone = 'positive' }) => {
  return (
    <div
      className="progress-track" data-tone={tone} role="progressbar"
      aria-valuenow={value} aria-valuemin={0} aria-valuemax={100} data-testid="capital-progress"
    >
      <span className="progress-fill" style={{ width: `${Math.min(100, value)}%` }} />
    </div>
  )
})
CapitalProgressBar.displayName = 'CapitalProgressBar'
