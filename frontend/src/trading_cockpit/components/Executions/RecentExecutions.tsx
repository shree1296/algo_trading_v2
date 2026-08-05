/**
 * RecentExecutions — Recent trade executions widget.
 *
 * Displays: Time | Symbol | Action | Qty | Entry | Exit | PnL | Status
 * Uses shared widget infrastructure: WidgetContainer, WidgetBody, ConnectionStateOverlay.
 * No hardcoded defaults.
 */

import React, { useMemo } from 'react';
import { useTradingCockpitStream } from '../../../dashboard_v2/Hooks/useTradingCockpitStream';
import { WidgetContainer, WidgetBody, ConnectionStateOverlay } from '../../../shared/components/widget';

// ---------- Empty state ----------

const EMPTY_STATE: React.ReactNode = React.createElement('div', { style: { flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#64748B', fontSize: 11, fontWeight: 700 } }, 'No executions yet');

// ---------- Header row ----------

const HEADER_ROW: React.ReactNode = React.createElement('div', { style: { display: 'grid', gridTemplateColumns: '52px 1fr 48px 56px', gap: 4, padding: '4px 8px', background: '#0B1220', borderRadius: 8, color: '#94A3B8', fontSize: 8, fontWeight: 900, textTransform: 'uppercase', flexShrink: 0, marginBottom: 4 } },
  React.createElement('div', null, 'Time'),
  React.createElement('div', null, 'Symbol'),
  React.createElement('div', null, 'Side'),
  React.createElement('div', null, 'Status')
);

// ---------- Trade row renderer ----------

function TradeRow(props: { id: string; time: string; symbol: string; side: string; status: string }): React.ReactElement {
  const sideColor = props.side === 'BUY CE' ? '#22C55E' : '#EF4444';
  const statusColor = props.status === 'Closed' ? '#22C55E' : props.status === 'Rejected' ? '#EF4444' : '#F59E0B';

  return React.createElement('div', { style: { display: 'grid', gridTemplateColumns: '52px 1fr 48px 56px', gap: 4, padding: '5px 8px', borderBottom: '1px solid #1E293B', color: '#E2E8F0', fontSize: 10, fontFamily: "'JetBrains Mono', Consolas, monospace", fontWeight: 700 } },
    React.createElement('div', { style: { color: '#94A3B8' } }, props.time),
    React.createElement('div', { style: { overflow: 'hidden', textOverflow: 'ellipsis' } }, props.symbol),
    React.createElement('div', { style: { color: sideColor } }, props.side),
    React.createElement('div', { style: { color: statusColor, fontWeight: 900 } }, props.status)
  );
}

// ---------- Main component ----------

const RecentExecutions: React.FC = () => {
  const { trades, connected } = useTradingCockpitStream();

  const recentTrades = useMemo(() => trades.slice(0, 10), [trades]);

  const isEmpty = recentTrades.length === 0;

  const rows = recentTrades.map((t) =>
    React.createElement(TradeRow, { key: t.id, id: t.id, time: t.time || '--:--', symbol: t.symbol, side: t.side, status: t.status })
  );

  const bodyChildren = React.createElement('div', { style: { flex: 1, overflowY: 'auto', minHeight: 0 } },
    ...(isEmpty ? [] : [HEADER_ROW, ...rows])
  );

  const widgetBody = React.createElement(WidgetBody, { loading: !connected && isEmpty, empty: isEmpty && !!connected, emptyState: EMPTY_STATE, children: bodyChildren } as any);

  const overlay = React.createElement(ConnectionStateOverlay, { state: connected ? 'connected' : 'disconnected', onReconnect: () => window.location.reload(), children: widgetBody } as any);

  return React.createElement(WidgetContainer, { title: 'Recent Executions', subtitle: 'Latest trades', children: overlay } as any);
};

export default React.memo(RecentExecutions);
