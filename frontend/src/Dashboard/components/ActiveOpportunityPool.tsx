import React, { memo, useMemo, useState } from 'react'
import { useDashboardContext } from '../providers/DashboardDataProvider'
import { Icon } from './Icon'
import { ScoreRing } from './ScoreRing'
import type { Opportunity, OpportunityDetail } from '../types/dashboard.types'

const NA = 'N/A'

const scoreToneVal = (s: number | null | undefined) => {
  if (s == null || Number.isNaN(s)) return 'muted'
  return s >= 90 ? 'positive' : s >= 80 ? 'primary' : s >= 70 ? 'warning' : 'danger'
}

/* ---------- Read-model display helpers (formatting only, no logic) ---------- */
const num = (v: number | null | undefined, digits = 0): string =>
  v == null || Number.isNaN(v) ? NA : v.toLocaleString('en-IN', { maximumFractionDigits: digits })

const inr = (v: number | null | undefined): string =>
  v == null || Number.isNaN(v) ? NA : `₹${num(v)}`

const pct = (v: number | null | undefined): string =>
  v == null || Number.isNaN(v) ? NA : `${num(v)}%`

const decisionBadgeTone = (state: string | null | undefined): string => {
  const s = (state ?? '').toUpperCase()
  if (s === 'ACCEPT') return 'positive'
  if (s === 'REJECT') return 'danger'
  if (s === 'WAIT') return 'warning'
  return 'muted' // WATCH / unknown
}

type DrawerTab = 'OVERVIEW' | 'DECISION' | 'RISK' | 'CAPITAL' | 'EXPLAIN'

const DRAWER_TABS: DrawerTab[] = ['OVERVIEW', 'DECISION', 'RISK', 'CAPITAL', 'EXPLAIN']

/* ---------- Details drawer ---------- */
const Row: React.FC<{ label: string; value: string; tone?: string }> = ({ label, value, tone }) => (
  <div className="factor-row">
    <span className="factor-label">{label}</span>
    <span className="factor-val" data-tone={tone}>{value}</span>
  </div>
)

const DetailsDrawer: React.FC<{ opp: Opportunity; detail: OpportunityDetail }> = memo(({ opp, detail }) => {
  const [activeTab, setActiveTab] = useState<DrawerTab>('OVERVIEW')
  const trace = opp.decisionTrace

  return (
    <aside className="details-drawer" data-testid="details-drawer" aria-label={`Details for ${opp.symbol}`}>
      <header className="drawer-head">
        <button className="drawer-star" type="button" aria-label="Toggle favourite"><Icon name="star" size={15} /></button>
        <div className="drawer-title">
          <span className="drawer-symbol">{opp.symbol}</span>
          <span className="drawer-meta">{opp.exchange} · {opp.assetType}</span>
        </div>
        <span className={`dir-badge ${opp.direction === 'BUY' ? 'is-buy' : 'is-sell'}`}>{opp.direction}</span>
        <ScoreRing value={opp.score} size={42} stroke={4} tone={scoreToneVal(opp.score)} />
        <button className="drawer-close" type="button" aria-label="Close details" data-testid="drawer-close"><Icon name="x" size={16} /></button>
      </header>

      <nav className="drawer-tabs" role="tablist">
        {DRAWER_TABS.map((t) => (
          <button key={t} role="tab" aria-selected={activeTab === t}
            className={`drawer-tab ${activeTab === t ? 'is-active' : ''}`}
            onClick={() => setActiveTab(t)}>{t}</button>
        ))}
      </nav>

      <div className="drawer-body">
        {activeTab === 'OVERVIEW' && (
          <div className="drawer-grid">
            <div>
              <h4 className="drawer-eyebrow">Score Breakdown</h4>
              <ul className="factor-list">
                {detail.factors.map((f) => (
                  <li className="factor-row" key={f.label}>
                    <span className="factor-label">{f.label}</span>
                    <span className="factor-bar"><span className="factor-fill" data-tone={scoreToneVal(f.value)} style={{ width: f.value != null && !Number.isNaN(f.value) ? `${Math.min(f.value, 100)}%` : '0%' }} /></span>
                    <span className="factor-val">{f.value != null && !Number.isNaN(f.value) ? `${f.value}/100` : NA}</span>
                  </li>
                ))}
              </ul>
              <div className="overall-score">
                <span>Overall Score</span>
                <b data-tone={scoreToneVal(detail.overall)}>{detail.overall != null && !Number.isNaN(detail.overall) ? detail.overall : NA}{detail.overall != null && !Number.isNaN(detail.overall) ? <small>/100</small> : null}</b>
              </div>
            </div>
            <div>
              <h4 className="drawer-eyebrow">Market Context</h4>
              <dl className="context-mini">
                <div><dt>Regime</dt><dd data-tone="positive">{detail.context.regime}</dd></div>
                <div><dt>Volatility</dt><dd data-tone="warning">{detail.context.volatility}</dd></div>
                <div><dt>Sentiment</dt><dd data-tone="positive">{detail.context.sentiment}</dd></div>
              </dl>
            </div>
          </div>
        )}

        {activeTab === 'DECISION' && (
          <div>
            <h4 className="drawer-eyebrow">Backend Decision</h4>
            <ul className="factor-list">
              <Row label="Decision" value={opp.decisionState ?? NA} tone={decisionBadgeTone(opp.decisionState)} />
              <Row label="Decision Score" value={num(opp.decisionScore)} />
              <Row label="AI Rank" value={num(opp.rank)} />
              <Row label="Priority" value={num(opp.priority)} />
            </ul>
          </div>
        )}

        {activeTab === 'RISK' && (
          <div>
            <h4 className="drawer-eyebrow">Risk Verdict</h4>
            <ul className="factor-list">
              <Row label="Risk" value={String(opp.risk ?? NA)} tone={decisionBadgeTone(String(opp.risk))} />
              <Row label="Reward/Risk" value={num(opp.rewardRisk, 2)} />
              <Row label="Liquidity" value={num(opp.liquidity, 0)} />
            </ul>
            <h4 className="drawer-eyebrow">Rejected Factors</h4>
            {Array.isArray(opp.rejectedFactors) && opp.rejectedFactors.length > 0 ? (
              <ul className="factor-list">
                {opp.rejectedFactors.map((rf, i) => (
                  <li className="factor-row" key={`rf-${i}`}>
                    <span className="factor-label">{rf}</span>
                    <span className="factor-val" data-tone="danger">Blocked</span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="context-mini" style={{ paddingTop: 4 }}>{NA}</p>
            )}
          </div>
        )}

        {activeTab === 'CAPITAL' && (
          <div>
            <h4 className="drawer-eyebrow">Capital Competition</h4>
            <ul className="factor-list">
              <Row label="Capital" value={inr(opp.capital)} />
              <Row label="Capital %" value={pct(opp.capitalPercent)} />
              <Row label="Quantity" value={num(opp.quantity)} />
            </ul>
          </div>
        )}

        {activeTab === 'EXPLAIN' && (
          <div>
            <h4 className="drawer-eyebrow">Decision Trace</h4>
            {trace ? (
              <ul className="factor-list">
                <Row label="Expected Value" value={num(trace.expectedValue, 2)} />
                <Row label="Risk Score" value={num(trace.riskScore)} />
                <Row label="Capital Score" value={num(trace.capitalScore)} />
                <Row label="Allocation Rank" value={num(trace.allocationRank)} />
                <Row label="Rejection Reason" value={trace.rejectionReason ?? NA} />
                <Row label="Trace ID" value={opp.traceId ?? NA} />
                <Row label="Timestamp" value={trace.timestamp != null ? new Date(trace.timestamp * 1000).toLocaleString() : NA} />
                <Row label="Model Version" value={trace.modelVersion ?? NA} />
                <Row label="Last Evaluated" value={opp.updated ?? NA} />
              </ul>
            ) : (
              <p className="context-mini" style={{ paddingTop: 4 }}>{NA}</p>
            )}
            <h4 className="drawer-eyebrow">EV Reasoning</h4>
            {opp.evReasoning ? (
              <p className="context-mini" style={{ paddingTop: 4 }}>{typeof opp.evReasoning === 'string' ? opp.evReasoning : JSON.stringify(opp.evReasoning)}</p>
            ) : (
              <p className="context-mini" style={{ paddingTop: 4 }}>{NA}</p>
            )}
          </div>
        )}
      </div>

      <footer className="drawer-actions">
        <button type="button" className="btn btn-ghost" data-testid="decision-details-btn">DECISION DETAILS</button>
        <button type="button" className="btn btn-primary" data-testid="ai-report-btn">AI REPORT</button>
      </footer>
    </aside>
  )
})
DetailsDrawer.displayName = 'DetailsDrawer'

/* ---------- Main ---------- */
export const ActiveOpportunityPool: React.FC = memo(() => {
  const { data, assetFilter, setAssetFilter } = useDashboardContext()
  const pool = data.pool

  const rows = useMemo(
    () => (assetFilter === 'All' ? pool.opportunities : pool.opportunities.filter((o) => o.assetType === assetFilter)),
    [pool.opportunities, assetFilter],
  )
  const selected = pool.opportunities[0]

  return (
    <section className="pool" aria-label="Active opportunity pool" data-testid="active-opportunity-pool">
      <header className="pool-header">
        <div className="pool-title-wrap">
          <h2 className="pool-title">ACTIVE OPPORTUNITY POOL</h2>
          <span className="pool-count">{pool.opportunities.length}</span>
          <span className="hero-live"><span className="live-dot" /> LIVE</span>
          <p className="pool-sub">Unified view of all AI-identified opportunities competing for capital allocation</p>
        </div>
        <div className="pool-tools">
          <label className="pool-search">
            <Icon name="search" size={14} />
            <input type="text" placeholder="Search symbol / strategy..." data-testid="pool-search" aria-label="Search opportunities" />
          </label>
          <button type="button" className="tool-btn" data-testid="filters-btn"><Icon name="filter" size={14} /> Filters</button>
          <button type="button" className="tool-btn"><Icon name="maximize" size={14} /></button>
        </div>
      </header>

      <div className="pool-summary">
        {pool.summary.map((s) => (
          <article className="summary-card" key={s.id} data-tone={s.tone} data-testid={`pool-summary-${s.id}`}>
            <span className="summary-icon" data-tone={s.tone}><Icon name={s.icon} size={16} /></span>
            <div className="summary-body">
              <span className="summary-label">{s.label}</span>
              <span className="summary-value">{s.value}</span>
              <span className="summary-sub">{s.sub}</span>
            </div>
          </article>
        ))}
      </div>

      <div className="pool-main">
        <div className="pool-left">
          <div className="filter-bar" data-testid="filter-bar">
            <label className="filter-select">
              <span className="filter-cap">ASSET TYPE</span>
              <select value={assetFilter} onChange={(e) => setAssetFilter(e.target.value)} data-testid="asset-type-filter">
                <option value="All">All</option>
              </select>
            </label>
            <button type="button" className="clear-all" onClick={() => setAssetFilter('All')} data-testid="clear-all">CLEAR ALL</button>
          </div>

          <div className="table-scroll">
            <table className="opp-table" data-testid="opp-table">
              <thead>
                <tr>
                  <th>RANK</th><th>SYMBOL</th><th>DIRECTION</th><th>STRATEGY</th>
                  <th className="th-sort">SCORE ▾</th><th>PROB.</th><th>EV (R)</th><th>DECISION</th><th>CAPITAL REQ.</th><th>STATUS</th><th>UPDATED</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((o) => (
                  <tr key={o.id} data-testid={`opp-row-${o.id}`} tabIndex={0}>
                    <td>
                      <div className="rank-cell">
                        <button className={`row-star ${o.starred ? 'is-on' : ''}`} type="button" aria-label="favourite" ><Icon name="star" size={12} /></button>
                        <span className="rank-num">{o.rank}</span>
                      </div>
                    </td>
                    <td><div className="sym-cell"><span className="sym-name">{o.symbol}</span><span className="sym-exch">{o.exchange}</span></div></td>
                    <td><span className={`dir-badge sm ${o.direction === 'BUY' ? 'is-buy' : 'is-sell'}`}>{o.direction}<Icon name={o.direction === 'BUY' ? 'arrow-up' : 'arrow-down'} size={10} /></span></td>
                    <td><div className="strat-cell"><span className="strat-name">{o.strategy}</span><span className="strat-kind">{o.strategyKind}</span></div></td>
                    <td><ScoreRing value={o.score} size={34} stroke={3} tone={scoreToneVal(o.score)} /></td>
                    <td>
                      <div className="prob-cell">
                        <span className="prob-pct">{o.probability != null && !Number.isNaN(o.probability) ? `${o.probability}%` : NA}</span>
                        <span className="prob-bar"><span className="prob-fill" data-tone={scoreToneVal(o.probability)} style={{ width: o.probability != null && !Number.isNaN(o.probability) ? `${Math.min(o.probability, 100)}%` : '0%' }} /></span>
                        <span className="prob-label">{o.probabilityLabel}</span>
                      </div>
                    </td>
                    <td><span className="ev-val">{o.ev != null && !Number.isNaN(o.ev) ? o.ev.toFixed(2) : "—"}</span></td>
                    <td><span className="status-badge" data-status={o.decisionState ?? 'WATCH'}>{o.decisionState ?? 'N/A'}</span></td>
                    <td><div className="cap-cell"><span>{o.capitalReq}</span><span className="cap-qty">{o.qty}</span></div></td>
                    <td><span className="status-badge" data-status={o.status}>{o.status}</span></td>
                    <td><div className="upd-cell"><span className="mono">{o.updated}</span><span className="upd-ago">{o.updatedAgo}</span></div></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <footer className="pool-footer">
            <span className="pool-footer-info">Showing {rows.length} of {pool.opportunities.length} opportunities</span>
          </footer>
        </div>

        {selected && <DetailsDrawer opp={selected} detail={pool.selectedDetail} />}
      </div>
    </section>
  )
})
ActiveOpportunityPool.displayName = 'ActiveOpportunityPool'

