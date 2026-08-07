import React, { memo, useMemo } from 'react'
import { useDashboardContext } from '../providers/DashboardDataProvider'
import { Icon } from './Icon'
import { ScoreRing } from './ScoreRing'
import type { Opportunity, OpportunityDetail } from '../types/dashboard.types'

const scoreToneVal = (s: number) => (s >= 90 ? 'positive' : s >= 80 ? 'primary' : s >= 70 ? 'warning' : 'danger')

/* ---------- Details drawer ---------- */
const DetailsDrawer: React.FC<{ opp: Opportunity; detail: OpportunityDetail }> = memo(({ opp, detail }) => {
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
        {['OVERVIEW', 'RISK', 'CAPITAL'].map((t, i) => (
          <button key={t} role="tab" aria-selected={i === 0} className={`drawer-tab ${i === 0 ? 'is-active' : ''}`}>{t}</button>
        ))}
      </nav>

      <div className="drawer-body">
        <div className="drawer-grid">
          <div>
            <h4 className="drawer-eyebrow">Score Breakdown</h4>
            <ul className="factor-list">
              {detail.factors.map((f) => (
                <li className="factor-row" key={f.label}>
                  <span className="factor-label">{f.label}</span>
                  <span className="factor-bar"><span className="factor-fill" data-tone={scoreToneVal(f.value)} style={{ width: `${f.value}%` }} /></span>
                  <span className="factor-val">{f.value}/100</span>
                </li>
              ))}
            </ul>
            <div className="overall-score">
              <span>Overall Score</span>
              <b data-tone={scoreToneVal(detail.overall)}>{detail.overall}<small>/100</small></b>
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

        <h4 className="drawer-eyebrow">Key Levels</h4>
        <ul className="level-list">
          {detail.levels.map((l) => (
            <li className="level-item" key={l.label} data-tone={l.tone}>
              <span className="level-dot" /> <span className="level-label">{l.label}</span>
              <span className="level-val">{l.value}</span>
            </li>
          ))}
        </ul>
      </div>

      <footer className="drawer-actions">
        <button type="button" className="btn btn-ghost" data-testid="view-details-btn">VIEW DETAILS</button>
        <button type="button" className="btn btn-primary" data-testid="allocate-capital-btn">ALLOCATE CAPITAL</button>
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
                  <th className="th-sort">SCORE ▾</th><th>PROB.</th><th>EV (R)</th><th>CAPITAL REQ.</th><th>STATUS</th><th>UPDATED</th>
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
                        <span className="prob-pct">{o.probability}%</span>
                        <span className="prob-bar"><span className="prob-fill" data-tone={scoreToneVal(o.probability)} style={{ width: `${o.probability}%` }} /></span>
                        <span className="prob-label">{o.probabilityLabel}</span>
                      </div>
                    </td>
                    <td><span className="ev-val">{o.ev != null && !Number.isNaN(o.ev) ? o.ev.toFixed(2) : "—"}</span></td>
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
