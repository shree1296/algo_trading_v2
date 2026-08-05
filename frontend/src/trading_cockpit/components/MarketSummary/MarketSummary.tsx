import React from 'react';
import { useMarketStreamAnalytics, useMarketStreamConnection } from '../../../shared/hooks/useMarketStream';
import {
  WidgetContainer,
  WidgetBody,
} from '../../../shared/components/widget';
import {
  COLOR_SUCCESS,
  COLOR_DANGER,
  COLOR_WARNING,
  COLOR_MUTED,
  COLOR_TEXT,
  COLOR_TEXT_PRIMARY,
  COLOR_PANEL,
  COLOR_BORDER,
  FONT_MONO,
  FONT_SIZE_XS,
  FONT_SIZE_SM,
  FONT_SIZE_MD,
  SPACING_SM,
  SPACING_XS,
  SPACING_XXS,
  SPACING_XL,
  SPACING_LG,
} from '../../../shared/theme/colors';
import { TrendingUp, TrendingDown, Minus, BarChart3, Shield, Zap, Activity } from 'lucide-react';

function getSentimentColor(sent: string | null): string {
  const s = (sent || '').toLowerCase();
  if (s.includes('bullish')) return COLOR_SUCCESS;
  if (s.includes('bearish')) return COLOR_DANGER;
  return COLOR_MUTED;
}

function getRegimeColor(regime: string | null): string {
  const r = (regime || '').toLowerCase();
  if (r.includes('bullish') || r.includes('trending')) return COLOR_SUCCESS;
  if (r.includes('bearish') || r.includes('distribution')) return COLOR_DANGER;
  return COLOR_WARNING;
}

function getSentimentIcon(sent: string | null): React.ReactElement {
  const s = (sent || '').toLowerCase();
  if (s.includes('bullish')) return <TrendingUp size={12} className="text-emerald-400" />;
  if (s.includes('bearish')) return <TrendingDown size={12} className="text-rose-400" />;
  return <Minus size={12} className="text-slate-400" />;
}

function Metric(props: { icon: React.ReactNode; label: string; value: string; valueColor?: string }): React.ReactElement {
  return React.createElement('div', {
    style: {
      background: COLOR_PANEL,
      border: `1px solid ${COLOR_BORDER}`,
      borderRadius: 10,
      padding: `${SPACING_XS}px ${SPACING_XS}px`,
    },
  },
    React.createElement('div', { style: { display: 'flex', alignItems: 'center', gap: 4, marginBottom: SPACING_XS } },
      React.createElement('span', { style: { display: 'flex' } }, props.icon),
      React.createElement('span', {
        style: {
          color: COLOR_MUTED,
          fontSize: FONT_SIZE_XS,
          fontWeight: 900,
          textTransform: 'uppercase',
          letterSpacing: '0.06em',
        },
      }, props.label)
    ),
React.createElement('div', {
        style: {
          color: props.valueColor || COLOR_TEXT_PRIMARY,
          fontSize: FONT_SIZE_SM,
          fontWeight: 900,
          fontFamily: FONT_MONO,
        },
      }, props.value)
  );
}

const MarketSummary: React.FC = () => {
  const niftyAnalytics = useMarketStreamAnalytics('NIFTY');
  const { connectionState } = useMarketStreamConnection();
  const isDisconnected = connectionState === 'disconnected' || connectionState === 'unavailable';

  const regime = niftyAnalytics?.regime || null;
  const pcr = niftyAnalytics?.pcr ?? null;
  const maxPain = niftyAnalytics?.maxPain ?? null;
  const sentiment = niftyAnalytics?.sentiment || null;

  const marketRegime = regime || '--';
  const moneyFlow = sentiment && sentiment.toLowerCase().includes('bullish') ? 'Positive' : sentiment && sentiment.toLowerCase().includes('bearish') ? 'Negative' : 'Neutral';
  const breadth = sentiment && sentiment.toLowerCase().includes('bullish') ? 'Strong' : sentiment && sentiment.toLowerCase().includes('bearish') ? 'Weak' : 'Balanced';
  const aiBias = sentiment || '--';
  const confidence = pcr != null ? (pcr > 1.0 ? 'High' : pcr > 0.7 ? 'Moderate' : 'Low') : '--';
  const confidencePct = pcr != null ? Math.min(Math.round(pcr * 85), 99) : null;

  return (
    <WidgetContainer
      title="Current Market Summary"
      connectionState={isDisconnected ? 'disconnected' : 'connected'}
      style={{ padding: SPACING_XS }}
    >
      <WidgetBody
        loading={false}
        empty={false}
        error={isDisconnected ? 'Waiting for Market Feed…' : undefined}
      >
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(7, 1fr)', gap: SPACING_XS }}>
          <Metric
            icon={<Zap size={12} color={COLOR_WARNING} />}
            label="Market Regime"
            value={marketRegime}
            valueColor={getRegimeColor(regime)}
          />
          <Metric
            icon={<Activity size={12} color="#A855F7" />}
            label="PCR"
            value={pcr !== null ? pcr.toFixed(2) : '--'}
          />
          <Metric
            icon={<Shield size={12} color="#3B82F6" />}
            label="Max Pain"
            value={maxPain !== null ? maxPain.toLocaleString() : '--'}
          />
          <Metric
            icon={<TrendingUp size={12} color={COLOR_SUCCESS} />}
            label="Money Flow"
            value={moneyFlow}
            valueColor={moneyFlow === 'Positive' ? COLOR_SUCCESS : moneyFlow === 'Negative' ? COLOR_DANGER : COLOR_MUTED}
          />
          <Metric
            icon={<BarChart3 size={12} color={COLOR_SUCCESS} />}
            label="Market Breadth"
            value={breadth}
            valueColor={breadth === 'Strong' ? COLOR_SUCCESS : breadth === 'Weak' ? COLOR_DANGER : COLOR_MUTED}
          />
          <Metric
            icon={getSentimentIcon(sentiment)}
            label="AI Market Bias"
            value={aiBias}
            valueColor={aiBias !== '--' ? getSentimentColor(sentiment) : COLOR_MUTED}
          />
          <Metric
            icon={<Zap size={12} color="#A855F7" />}
            label="Confidence"
            value={confidencePct !== null ? confidencePct + '%' : confidence}
            valueColor={confidence === 'High' ? COLOR_SUCCESS : confidence === 'Moderate' ? COLOR_WARNING : COLOR_MUTED}
          />
        </div>
      </WidgetBody>
    </WidgetContainer>
  );
};

export default React.memo(MarketSummary);
