/**
 * OptionChainSummary — Lightweight market intelligence card.
 * Displays PCR, Max Pain, ATM, Sentiment, Regime for NIFTY and BANKNIFTY.
 * Uses MarketStreamProvider as single source of truth.
 * No hardcoded defaults.
 */

import React, { useMemo } from 'react';
import { useMarketStreamAnalytics, useMarketStreamConnection } from '../../shared/hooks/useMarketStream';
import { WidgetContainer, WidgetBody, ConnectionStateOverlay } from '../../shared/components/widget';
import { BarChart3, Shield, Zap, Activity, TrendingUp, TrendingDown, Minus } from 'lucide-react';

// ---------- Sentiment helpers ----------

function getSentimentIcon(sent: string | null): React.ReactElement {
  const s = (sent || '').toLowerCase();
  if (s.includes('bullish')) return <TrendingUp size={14} className="text-emerald-400" />;
  if (s.includes('bearish')) return <TrendingDown size={14} className="text-rose-400" />;
  return <Minus size={14} className="text-slate-400" />;
}

function getSentimentColor(sent: string | null): string {
  const s = (sent || '').toLowerCase();
  if (s.includes('bullish')) return '#22C55E';
  if (s.includes('bearish')) return '#EF4444';
  return '#94A3B8';
}

// ---------- MetricRow ----------

function MetricRow(props: { icon: React.ReactNode; label: string; value: string; valueColor?: string }): React.ReactElement {
  const color = props.valueColor || '#E2E8F0';
  return React.createElement('div', null,
    React.createElement('div', { style: { display: 'flex', alignItems: 'center', gap: 4, marginBottom: 2 } },
      React.createElement('span', { style: { display: 'flex' } }, props.icon),
      React.createElement('span', { style: { color: '#94A3B8', fontSize: 8, fontWeight: 900, textTransform: 'uppercase', letterSpacing: '0.06em' } }, props.label)
    ),
    React.createElement('div', { style: { color, fontSize: 13, fontWeight: 900, fontFamily: "'JetBrains Mono', Consolas, monospace" } }, props.value)
  );
}

// ---------- IndexCard ----------

function IndexCard(props: { title: string; pcr: number | null; maxPain: number | null; atm: number | null; sentiment: string | null; regime: string | null }): React.ReactElement {
  return React.createElement('div', { style: { background: '#050A14', border: '1px solid #1E293B', borderRadius: 12, padding: 14 } },
    React.createElement('div', { style: { color: '#F8FAFC', fontSize: 12, fontWeight: 900, marginBottom: 10 } }, props.title),
    React.createElement('div', { style: { display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 } },
      MetricRow({ icon: React.createElement(BarChart3, { size: 14 }), label: 'PCR', value: props.pcr !== null ? props.pcr.toFixed(2) : '--' }),
      MetricRow({ icon: React.createElement(Shield, { size: 14 }), label: 'Max Pain', value: props.maxPain !== null ? props.maxPain.toLocaleString() : '--' }),
      MetricRow({ icon: React.createElement(Zap, { size: 14 }), label: 'ATM Strike', value: props.atm !== null && props.atm > 0 ? props.atm.toLocaleString() : '--' }),
      MetricRow({ icon: getSentimentIcon(props.sentiment), label: 'Sentiment', value: props.sentiment || '--', valueColor: props.sentiment ? getSentimentColor(props.sentiment) : '#94A3B8' }),
      MetricRow({ icon: React.createElement(Activity, { size: 14 }), label: 'Regime', value: props.regime || '--', valueColor: '#94A3B8' })
    )
  );
}

// ---------- Empty state ----------

const EMPTY_STATE: React.ReactElement = React.createElement('div', { style: { flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#64748B', fontSize: 11, fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.08em' } }, 'Waiting for market feed...');

// ---------- Main component ----------

const OptionChainSummary: React.FC = () => {
  const niftyAnalytics = useMarketStreamAnalytics('NIFTY');
  const bankniftyAnalytics = useMarketStreamAnalytics('BANKNIFTY');
  const { connectionState, latencyMs } = useMarketStreamConnection();

  const lastUpdate = niftyAnalytics?.timestamp ? niftyAnalytics.timestamp * 1000 : null;
  const age = lastUpdate ? Date.now() - lastUpdate : 0;
  const isStale = age > 3000 && age <= 10000;
  const isLoading = connectionState === 'reconnecting' && !niftyAnalytics && !bankniftyAnalytics;
  const hasAnyData = niftyAnalytics?.pcr != null || bankniftyAnalytics?.pcr != null ||
    niftyAnalytics?.maxPain != null || bankniftyAnalytics?.maxPain != null;

  const niftySentiment: string | null = niftyAnalytics?.sentiment || null;
  const bankniftySentiment: string | null = bankniftyAnalytics?.sentiment || null;
  const niftyRegime: string | null = niftyAnalytics?.regime || null;
  const bankniftyRegime: string | null = bankniftyAnalytics?.regime || null;

  const metrics = useMemo(() => [
    { title: 'NIFTY 50', pcr: niftyAnalytics?.pcr || null, maxPain: niftyAnalytics?.maxPain || null, atm: niftyAnalytics?.atm || null, sentiment: niftySentiment, regime: niftyRegime },
    { title: 'BANKNIFTY', pcr: bankniftyAnalytics?.pcr || null, maxPain: bankniftyAnalytics?.maxPain || null, atm: bankniftyAnalytics?.atm || null, sentiment: bankniftySentiment, regime: bankniftyRegime },
  ], [niftyAnalytics, bankniftyAnalytics, niftySentiment, bankniftySentiment, niftyRegime, bankniftyRegime]);

  return (
    <WidgetContainer title="Option Chain Summary" subtitle="PCR - Max Pain - Sentiment - Regime" latency={latencyMs} lastUpdated={lastUpdate} connectionState={connectionState} style={{ padding: 14 }}>
      <ConnectionStateOverlay state={connectionState} isStale={isStale} staleAge={age} lastUpdate={lastUpdate} onReconnect={() => window.location.reload()}>
        <WidgetBody loading={isLoading} empty={!hasAnyData && !isLoading} emptyState={EMPTY_STATE}>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
            {metrics.map((m) => (
              <IndexCard key={m.title} title={m.title} pcr={m.pcr} maxPain={m.maxPain} atm={m.atm} sentiment={m.sentiment} regime={m.regime} />
            ))}
          </div>
        </WidgetBody>
      </ConnectionStateOverlay>
    </WidgetContainer>
  );
};

export default React.memo(OptionChainSummary);
