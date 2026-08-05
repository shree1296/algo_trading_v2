/**
 * OpportunityQueue — Shows candidates waiting for execution.
 *
 * States: Waiting | Risk Review | Ready | Executing | Monitoring | Expired
 * Uses shared widget infrastructure: WidgetContainer, WidgetBody, ConnectionStateOverlay.
 * No hardcoded defaults.
 */

import React from 'react';
import { useOpportunityQueue } from '../../hooks/useOpportunityQueue';
import { WidgetContainer, WidgetBody, ConnectionStateOverlay } from '../../../shared/components/widget';

// ---------- State color helper ----------

function stateColor(state: string): string {
  switch (state) {
    case 'READY': return '#22C55E';
    case 'EXECUTING': return '#3B82F6';
    case 'RISK_REVIEW': return '#F59E0B';
    case 'WAITING': return '#94A3B8';
    case 'MONITORING': return '#A855F7';
    case 'EXPIRED': return '#EF4444';
    default: return '#94A3B8';
  }
}

// ---------- Empty state (memoized) ----------

const EMPTY_STATE: React.ReactNode = React.createElement('div', { style: { flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#64748B', fontSize: 11, fontWeight: 700 } }, 'No pending opportunities');

// ---------- Pending badge renderer ----------

function PendingBadge(props: { count: number }): React.ReactElement {
  return React.createElement('div', { style: { color: '#F59E0B', fontSize: 9, fontWeight: 900, background: '#F59E0B20', border: '1px solid #F59E0B44', borderRadius: 999, padding: '2px 8px' } }, String(props.count) + ' Pending');
}

// ---------- Opportunity row renderer ----------

function OpportunityRow(props: { symbol: string; type: string; probability: number; state: string }): React.ReactElement {
  return React.createElement('div', { style: { display: 'grid', gridTemplateColumns: '1fr 48px 1fr', gap: 4, padding: '6px 8px', borderBottom: '1px solid #1E293B' } },
    React.createElement('div', null,
      React.createElement('div', { style: { color: '#E2E8F0', fontSize: 10, fontWeight: 900 } }, props.symbol),
      React.createElement('div', { style: { color: '#94A3B8', fontSize: 8 } }, props.type)
    ),
    React.createElement('div', null,
      React.createElement('div', { style: { color: props.probability >= 60 ? '#22C55E' : '#F59E0B', fontSize: 11, fontWeight: 900 } }, String(props.probability) + '%')
    ),
    React.createElement('div', { style: { color: stateColor(props.state), fontSize: 9, fontWeight: 900, textTransform: 'uppercase', textAlign: 'right' } }, props.state.replace('_', ' '))
  );
}

// ---------- Main component ----------

const OpportunityQueue: React.FC = () => {
  const { opportunities, loading } = useOpportunityQueue();

  const isEmpty = !loading && opportunities.length === 0;

  const rows = opportunities.map((o, i) =>
    React.createElement(OpportunityRow, { key: o.symbol + '-' + i, symbol: o.symbol, type: o.type, probability: o.probability, state: o.state })
  );

  const bodyChildren = React.createElement('div', { style: { flex: 1, overflowY: 'auto', minHeight: 0 } }, ...rows);

  const widgetBody = React.createElement(WidgetBody, { loading: loading && opportunities.length === 0, empty: isEmpty, emptyState: EMPTY_STATE, children: bodyChildren } as any);

  const overlay = React.createElement(ConnectionStateOverlay, { state: 'connected', children: widgetBody } as any);

  return React.createElement(WidgetContainer, { title: 'Opportunity Queue', subtitle: 'Execution pipeline', action: React.createElement(PendingBadge, { count: opportunities.length }), children: overlay } as any);
};

export default React.memo(OpportunityQueue);
