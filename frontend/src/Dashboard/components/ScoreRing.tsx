import React, { memo } from 'react'
import type { Tone } from '../types/dashboard.types'

interface ScoreRingProps {
  value: number | null | undefined
  size?: number
  stroke?: number
  tone?: Tone
  label?: string
}

export const ScoreRing: React.FC<ScoreRingProps> = memo(
  ({ value, size = 40, stroke = 4, tone = 'positive', label }) => {
    const r = (size - stroke) / 2
    const c = 2 * Math.PI * r
    const v = value != null && !Number.isNaN(value) ? Math.max(0, Math.min(100, value)) : 0
    const dash = (v / 100) * c
    return (
      <span className="score-ring" style={{ width: size, height: size }} data-tone={tone} aria-label={value != null ? `Score ${value}` : 'Score N/A'}>
        <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} role="img">
          <circle cx={size / 2} cy={size / 2} r={r} className="ring-track" strokeWidth={stroke} fill="none" />
          <circle
            cx={size / 2} cy={size / 2} r={r} className="ring-value" strokeWidth={stroke} fill="none"
            strokeDasharray={value != null && !Number.isNaN(value) ? `${dash} ${c}` : `0 ${c}`} strokeLinecap="round"
            transform={`rotate(-90 ${size / 2} ${size / 2})`}
          />
        </svg>
        <span className="score-ring-label">{label ?? (value != null && !Number.isNaN(value) ? value : 'N/A')}</span>
      </span>
    )
  },
)
ScoreRing.displayName = 'ScoreRing'
