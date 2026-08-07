import React, { memo } from 'react'
import type { Tone } from '../types/dashboard.types'

interface MiniSparklineProps {
  data: number[]
  tone?: Tone
  width?: number
  height?: number
  variant?: 'bars' | 'line'
}

export const MiniSparkline: React.FC<MiniSparklineProps> = memo(
  ({ data, tone = 'primary', width = 68, height = 30, variant = 'bars' }) => {
    if (!data || data.length === 0) return null
    const max = Math.max(...data, 1)
    if (variant === 'line') {
      const step = width / (data.length - 1)
      const pts = data.map((d, i) => `${i * step},${height - (d / max) * height}`).join(' ')
      return (
        <svg className="sparkline" width={width} height={height} data-tone={tone} aria-hidden="true">
          <polyline points={pts} fill="none" strokeWidth={1.5} className="spark-line" />
        </svg>
      )
    }
    const gap = 1.6
    const bw = (width - gap * (data.length - 1)) / data.length
    return (
      <svg className="sparkline" width={width} height={height} data-tone={tone} aria-hidden="true">
        {data.map((d, i) => {
          const h = Math.max(2, (d / max) * height)
          return (
            <rect
              key={i} className="spark-bar" x={i * (bw + gap)} y={height - h}
              width={bw} height={h} rx={0.8}
              style={{ animationDelay: `${i * 24}ms` }}
            />
          )
        })}
      </svg>
    )
  },
)
MiniSparkline.displayName = 'MiniSparkline'
