/**
 * SystemHealthRibbon — Always-visible bottom ribbon.
 *
 * Displays: Market Feed | Broker | Execution | Learning | Latency |
 * Event Bus | Database | CPU | Memory.
 * Each shows GREEN / YELLOW / RED status.
 *
 * Uses shared useSystemHealthRibbon hook.
 * No hardcoded defaults.
 */

import React from 'react';
import { useSystemHealthRibbon } from '../../hooks/useSystemHealthRibbon';
import type { HealthStatus } from '../../types/health';

// ---------- Status color helper ----------

function statusColor(status: HealthStatus): string {
  switch (status) {
    case 'GREEN': return '#22C55E';
    case 'YELLOW': return '#F59E0B';
    case 'RED': return '#EF4444';
    default: return '#94A3B8';
  }
}

// ---------- Main component ----------

const SystemHealthRibbon: React.FC = () => {
  const { health, overall } = useSystemHealthRibbon();

  if (!health) return null;

  const overallDotColor = statusColor(overall);
  const entries = Object.entries(health) as [string, HealthStatus][];

  return React.createElement('div', { style: { background: '#0B1220', borderTop: '1px solid #1E293B', padding: '6px 16px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexShrink: 0, height: 32 } },
    // Left: overall status dot + label
    React.createElement('div', { style: { display: 'flex', alignItems: 'center', gap: 16 } },
      React.createElement('div', { style: { display: 'flex', alignItems: 'center', gap: 6 } },
        React.createElement('div', { style: { width: 6, height: 6, borderRadius: '50%', background: overallDotColor, boxShadow: '0 0 6px ' + overallDotColor } }),
        React.createElement('span', { style: { color: '#FFFFFF', fontSize: 9, fontWeight: 900, textTransform: 'uppercase', letterSpacing: '0.08em' } }, 'System Health')
      )
    ),
    // Right: individual health metrics
    React.createElement('div', { style: { display: 'flex', alignItems: 'center', gap: 12 } },
      ...entries.map(([key, value]) =>
        React.createElement('div', { key: key, style: { display: 'flex', alignItems: 'center', gap: 4 } },
          React.createElement('div', { style: { width: 5, height: 5, borderRadius: '50%', background: statusColor(value) } }),
          React.createElement('span', { style: { color: '#94A3B8', fontSize: 8, fontWeight: 900, textTransform: 'uppercase', letterSpacing: '0.04em' } },
            key.replace(/([A-Z])/g, ' $1').trim()
          )
        )
      )
    )
  );
};

export default React.memo(SystemHealthRibbon);
