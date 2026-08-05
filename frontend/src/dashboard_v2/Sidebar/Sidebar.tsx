/**
 * Sidebar — System Status, Market Status, Infrastructure panels.
 *
 * Sources data from live hooks: useDashboard, useIndexStream, useBrokerStatus.
 * No hardcoded values. Displays '--' or status messages when data is unavailable.
 */

import React, { useMemo } from 'react';
import { useBrokerStatus } from '../Hooks/useBrokerStatus';
import { useDashboard } from '../Hooks/useDashboard';
import { useIndexStream } from '../../hooks/useIndexStream';
import type { IndexStreamState } from '../../hooks/useIndexStream';

// ---------- StatusRow component ----------

function StatusRow(props: { label: string; value: string; color: string }): React.ReactElement {
  return React.createElement('div', { style: { display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '4px 0' } },
    React.createElement('span', { style: { color: '#94A3B8', fontWeight: 700, fontSize: 13 } }, props.label),
    React.createElement('span', { style: { fontWeight: 800, color: props.color, border: '1px solid ' + props.color, background: props.color + '20', borderRadius: 999, padding: '2px 8px', fontSize: 11 } }, props.value)
  );
}

// ---------- Divider ----------

function Divider(): React.ReactElement {
  return React.createElement('div', { style: { height: 1, background: '#1E293B', margin: '12px 0' } });
}

// ---------- Section title ----------

function SectionTitle(props: { title: string }): React.ReactElement {
  return React.createElement('div', { style: { fontWeight: 900, fontSize: 14, color: '#F8FAFC', marginBottom: 10 } }, props.title);
}

// ---------- Helpers ----------

function getConnectionStateLabel(connected: boolean): { value: string; color: string } {
  return connected
    ? { value: 'Live', color: '#22C55E' }
    : { value: 'Offline', color: '#EF4444' };
}

function getBrokerLabel(isConnected: boolean, sessionValid: boolean): { value: string; color: string } {
  if (!isConnected) return { value: 'Disconnected', color: '#EF4444' };
  if (!sessionValid) return { value: 'Session Expired', color: '#F59E0B' };
  return { value: 'Connected', color: '#22C55E' };
}

function getMarketRegimeLabel(na: IndexStreamState['niftyAnalytics'], ba: IndexStreamState['bankniftyAnalytics']): { value: string; color: string } {
  const regime = na?.regime ?? ba?.regime;
  if (!regime) return { value: '--', color: '#94A3B8' };
  const color = regime === 'BULLISH' ? '#22C55E' : regime === 'BEARISH' ? '#EF4444' : '#F59E0B';
  return { value: regime, color };
}

function getPcrLabel(na: IndexStreamState['niftyAnalytics'], ba: IndexStreamState['bankniftyAnalytics']): { value: string; color: string } {
  const p = na?.pcr ?? ba?.pcr;
  if (p == null) return { value: '--', color: '#94A3B8' };
  const color = p > 0.7 ? '#22C55E' : p > 0.5 ? '#F59E0B' : '#EF4444';
  return { value: p.toFixed(2), color };
}

function getMaxPainLabel(na: IndexStreamState['niftyAnalytics'], ba: IndexStreamState['bankniftyAnalytics']): { value: string; color: string } {
  const mp = na?.max_pain ?? ba?.max_pain;
  if (mp == null) return { value: '--', color: '#94A3B8' };
  return { value: mp.toLocaleString(), color: '#A855F7' };
}

function getSentimentLabel(na: IndexStreamState['niftyAnalytics'], ba: IndexStreamState['bankniftyAnalytics']): { value: string; color: string } {
  const sent = na?.sentiment ?? ba?.sentiment;
  if (!sent) return { value: '--', color: '#94A3B8' };
  const lower = sent.toLowerCase();
  const color = lower.includes('bullish') ? '#22C55E' : lower.includes('bearish') ? '#EF4444' : '#F59E0B';
  return { value: sent, color };
}

function getLatencyLabel(ms: number | null | undefined): { value: string; color: string } {
  if (ms == null) return { value: '--', color: '#94A3B8' };
  const color = ms < 50 ? '#22C55E' : ms < 100 ? '#F59E0B' : '#EF4444';
  return { value: String(ms) + ' ms', color };
}

// ---------- Main component ----------

export default function Sidebar() {
  const { isConnected: brokerConnected, sessionValid, pendingOrders, openPositions, lastError } = useBrokerStatus();
  const { data: dashboard } = useDashboard();
  const { connected, niftyAnalytics, bankniftyAnalytics } = useIndexStream();

  const connectionLabel = useMemo(() => getConnectionStateLabel(connected), [connected]);
  const brokerLabel = useMemo(() => getBrokerLabel(brokerConnected, sessionValid), [brokerConnected, sessionValid]);
  const regimeLabel = useMemo(() => getMarketRegimeLabel(niftyAnalytics, bankniftyAnalytics), [niftyAnalytics, bankniftyAnalytics]);
  const pcrLabel = useMemo(() => getPcrLabel(niftyAnalytics, bankniftyAnalytics), [niftyAnalytics, bankniftyAnalytics]);
  const maxPainLabel = useMemo(() => getMaxPainLabel(niftyAnalytics, bankniftyAnalytics), [niftyAnalytics, bankniftyAnalytics]);
  const sentimentLabel = useMemo(() => getSentimentLabel(niftyAnalytics, bankniftyAnalytics), [niftyAnalytics, bankniftyAnalytics]);
  const latencyLabel = useMemo(() => getLatencyLabel(dashboard?.latencyMs), [dashboard]);

  return React.createElement('div', { style: { height: '100%', background: '#0B1220', border: '1px solid #1E293B', borderRadius: 12, padding: 16, overflow: 'auto', fontFamily: "'Inter', sans-serif" } },
    // System Status
    React.createElement(SectionTitle, { title: 'System Status' }),
    React.createElement(StatusRow, { label: 'AI Health', value: brokerConnected ? 'Healthy' : 'Offline', color: brokerConnected ? '#22C55E' : '#EF4444' }),
    React.createElement(StatusRow, { label: 'Broker', value: brokerLabel.value, color: brokerLabel.color }),
    React.createElement(StatusRow, { label: 'Connection', value: connectionLabel.value, color: connectionLabel.color }),
    React.createElement(Divider, null),

    // Market Status
    React.createElement(SectionTitle, { title: 'Market Status' }),
    React.createElement(StatusRow, { label: 'Market Regime', value: regimeLabel.value, color: regimeLabel.color }),
    React.createElement(StatusRow, { label: 'Sentiment', value: sentimentLabel.value, color: sentimentLabel.color }),
    React.createElement(StatusRow, { label: 'PCR', value: pcrLabel.value, color: pcrLabel.color }),
    React.createElement(StatusRow, { label: 'Max Pain', value: maxPainLabel.value, color: maxPainLabel.color }),
    React.createElement(Divider, null),

    // Infrastructure
    React.createElement(SectionTitle, { title: 'Infrastructure' }),
    React.createElement(StatusRow, { label: 'Latency', value: latencyLabel.value, color: latencyLabel.color }),
    lastError ? React.createElement(StatusRow, { label: 'Last Error', value: String(lastError).slice(0, 30), color: '#EF4444' }) : null,
    React.createElement(StatusRow, { label: 'Pending Orders', value: String(pendingOrders), color: pendingOrders > 0 ? '#F59E0B' : '#22C55E' }),
    React.createElement(StatusRow, { label: 'Open Positions', value: String(openPositions), color: openPositions > 0 ? '#22C55E' : '#94A3B8' })
  );
}
