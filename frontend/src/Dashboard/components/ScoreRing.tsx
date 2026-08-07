import React, { memo } from 'react'
import type { Tone } from '../types/dashboard.types'

interface ScoreRingProps {
  value: number
  size?: number
  stroke?: number
  tone?: Tone
  label?: string
}

export const ScoreRing: React.FC<ScoreRingProps> = memo(
  ({ value, size = 40, stroke = 4, tone = 'positive', label }) => {
    const r = (size - stroke) / 2
    const c = 2 * Math.PI * r
    const dash = (value / 100) * c
    return (
      <span className="score-ring" style={{ width: size, height: size }} data-tone={tone} aria-label={`Score ${value}`}>
        <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} role="img">
          <circle cx={size / 2} cy={size / 2} r={r} className="ring-track" strokeWidth={stroke} fill="none" />
          <circle
            cx={size / 2} cy={size / 2} r={r} className="ring-value" strokeWidth={stroke} fill="none"
            strokeDasharray={`${dash} ${c}`} strokeLinecap="round"
            transform={`rotate(-90 ${size / 2} ${size / 2})`}
          />
        </svg>
        <span className="score-ring-label">{label ?? value}</span>
      </span>
    )
  },
)
ScoreRing.displayName = 'ScoreRing'
