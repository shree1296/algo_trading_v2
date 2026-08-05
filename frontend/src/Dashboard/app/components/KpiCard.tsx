import React from 'react';

/**
 * KpiCard — Top summary card for the Dashboard KPI row.
 *
 * This is the missing component referenced by `KpiCardsRow.tsx`.
 * It completes the unfinished Dashboard UI module.
 *
 * Props (spread from KpiCardsRow entries):
 *   iconType  — 'grid' | 'target' | 'star' | 'shield' | 'chart' | 'trend' | 'brain'
 *   color     — 'teal' | 'orange' | 'purple' | 'green'
 *   label     — uppercase KPI label
 *   value     — primary display value
 *   sub       — secondary caption
 *   large     — optional; renders a larger emphasis
 *   valueLarge— optional; renders value with larger font
 */

type KpiIconType = 'grid' | 'target' | 'star' | 'shield' | 'chart' | 'trend' | 'brain';
type KpiColor = 'teal' | 'orange' | 'purple' | 'green';

interface KpiCardProps {
  id: string;
  iconType: KpiIconType;
  color: KpiColor;
  label: string;
  value: string;
  sub: string;
  large?: boolean;
  valueLarge?: boolean;
}

const COLOR_MAP: Record<KpiColor, string> = {
  teal: '#00d4aa',
  orange: '#f97316',
  purple: '#8b5cf6',
  green: '#22c55e',
};

function KpiIcon({ type, color }: { type: KpiIconType; color: string }) {
const common = {
    width: 16,
    height: 16,
    viewBox: '0 0 24 24',
    fill: 'none',
    stroke: color,
    strokeWidth: 2,
    strokeLinecap: 'round' as const,
    strokeLinejoin: 'round' as const,
  };

  switch (type) {
    case 'grid':
      return (
        <svg {...common}>
          <rect x="3" y="3" width="7" height="7" rx="1" />
          <rect x="14" y="3" width="7" height="7" rx="1" />
          <rect x="3" y="14" width="7" height="7" rx="1" />
          <rect x="14" y="14" width="7" height="7" rx="1" />
        </svg>
      );
    case 'target':
      return (
        <svg {...common}>
          <circle cx="12" cy="12" r="9" />
          <circle cx="12" cy="12" r="5" />
          <circle cx="12" cy="12" r="1" />
        </svg>
      );
    case 'star':
      return (
        <svg {...common}>
          <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2" />
        </svg>
      );
    case 'shield':
      return (
        <svg {...common}>
          <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
          <path d="M9 12l2 2 4-4" />
        </svg>
      );
    case 'chart':
      return (
        <svg {...common}>
          <path d="M3 3v18h18" />
          <path d="M7 16l4-4 4 4 4-4" />
        </svg>
      );
    case 'trend':
      return (
        <svg {...common}>
          <polyline points="3 17 9 11 13 15 21 7" />
          <polyline points="15 7 21 7 21 13" />
        </svg>
      );
    case 'brain':
      return (
        <svg {...common}>
          <path d="M9.5 2A2.5 2.5 0 0 1 12 4.5v15a2.5 2.5 0 0 1-4.96-.46 2.5 2.5 0 0 1-2.96-3.08 3 3 0 0 1-.34-5.58 2.5 2.5 0 0 1 1.32-4.24 2.5 2.5 0 0 1 4.44-1.14Z" />
          <path d="M14.5 2A2.5 2.5 0 0 0 12 4.5v15a2.5 2.5 0 0 0 4.96-.46 2.5 2.5 0 0 0 2.96-3.08 3 3 0 0 0 .34-5.58 2.5 2.5 0 0 0-1.32-4.24 2.5 2.5 0 0 0-4.44-1.14Z" />
        </svg>
      );
    default:
      return null;
  }
}

export default function KpiCard({ id, iconType, color, label, value, sub, large, valueLarge }: KpiCardProps) {
  const accent = COLOR_MAP[color] ?? '#00d4aa';

  return (
    <div
      key={id}
      className="section-card"
style={{
        display: 'flex',
        alignItems: 'center',
        gap: 10,
        padding: '7px 10px',
        minHeight: 60,
        background: 'var(--card-bg, #131c2e)',
        border: '1px solid var(--border-color, #22314d)',
        borderRadius: 'var(--radius-lg, 14px)',
      }}
    >
      {/* Icon */}
      <div
        style={{
          width: 26,
          height: 26,
          flexShrink: 0,
          borderRadius: 8,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          background: `${accent}1A`,
          border: `1px solid ${accent}33`,
        }}
      >
        <KpiIcon type={iconType} color={accent} />
      </div>

      {/* Content */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: 1, minWidth: 0 }}>
        <span
          style={{
            fontSize: 8,
            fontWeight: 700,
            letterSpacing: '0.07em',
            textTransform: 'uppercase',
            color: '#64748b',
            whiteSpace: 'nowrap',
            overflow: 'hidden',
            textOverflow: 'ellipsis',
          }}
        >
          {label}
        </span>
        <span
          style={{
            fontSize: valueLarge ? 18 : large ? 20 : 16,
            fontWeight: 800,
            lineHeight: 1.1,
            color: '#ffffff',
            fontFamily: "'JetBrains Mono', monospace",
            whiteSpace: 'nowrap',
            overflow: 'hidden',
            textOverflow: 'ellipsis',
          }}
        >
          {value}
        </span>
        <span
          style={{
            fontSize: 8,
            color: '#64748b',
            whiteSpace: 'nowrap',
            overflow: 'hidden',
            textOverflow: 'ellipsis',
          }}
        >
          {sub}
        </span>
      </div>
    </div>
  );
}
