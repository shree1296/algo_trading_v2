/**
 * LiveScannerLeaderboard — Hero widget showing strongest live opportunities.
 *
 * Mirrors the `LIVE SCANNER LEADERBOARD` card markup from tradingcockpitpage.md EXACTLY.
 * Columns: Rank | Instrument | Strategy | Score | Strength | LTP | OI | Trend
 *
 * Every displayed value originates from backend runtime via useScannerLeaderboard().
 * Fields not currently supplied by backend (LTP, OI, Trend, Strength) display '--'.
 */

import React from 'react';
import { useScannerLeaderboard } from '../../hooks/useScannerLeaderboard';
import { useDashboard } from '../../../dashboard_v2/Hooks/useDashboard';
import styles from '../../TradingCockpit.module.css';

// ── Helpers ──────────────────────────────────────────────────

function rankClass(rank: number): string {
  if (rank === 1) return styles['rank-1'];
  if (rank === 2) return styles['rank-2'];
  if (rank === 3) return styles['rank-3'];
  return '';
}

function scoreColor(score: number): string {
  if (score >= 70) return '#58a6ff';
  if (score >= 50) return '#d29922';
  return '#8b949e';
}

function stars(score: number): string {
  const filled = Math.max(0, Math.min(5, Math.round(score / 20)));
  return '★'.repeat(filled) + '☆'.repeat(5 - filled);
}

function strengthLabel(score: number): string {
  if (score >= 80) return 'Very Strong';
  if (score >= 65) return 'Strong';
  if (score >= 50) return 'Moderate';
  return 'Weak';
}

function trendSymbol(trend: string): string {
  if (trend === 'UP' || trend === 'up') return '\u2191';
  if (trend === 'DOWN' || trend === 'down') return '\u2193';
  return '--';
}

function trendClass(trend: string): string {
  if (trend === 'UP' || trend === 'up') return styles['trend-up'];
  if (trend === 'DOWN' || trend === 'down') return styles['trend-down'];
  return '';
}

// ── Main Component ───────────────────────────────────────────

const MAX_LIVE_CANDIDIDATES = 100;

const LiveScannerLeaderboard: React.FC = () => {
  const { candidates, loading } = useScannerLeaderboard();
  const dashboard = useDashboard();
  const visibleCandidates = candidates.slice(0, MAX_LIVE_CANDIDIDATES);

  return (
    <div className={styles.card}>
      {/* HEADER */}
      <div className={styles['card-header']}>
        <div>
          <span>LIVE SCANNER LEADERBOARD</span>{' '}
          <span className={`${styles.badge} ${styles.green}`}>LIVE</span>
        </div>
        <div className={styles['scanner-header-right']}>
          {dashboard?.data?.currentTime ?? '--:--:--'}
          {candidates.length > 0 ? (
            <strong>▸ {candidates.length} CANDIDATES</strong>
          ) : (
            <strong>▸ No Data CANDIDATES</strong>
          )}
        </div>
      </div>

      <div className={styles['scanner-scroll-shell']}>
        <table className={styles['scanner-table']}>
          <thead>
            <tr>
              <th>RANK</th>
              <th>INSTRUMENT</th>
              <th>STRATEGY</th>
              <th>SCORE</th>
              <th>STRENGTH</th>
              <th>LTP</th>
              <th>OI</th>
              <th>TREND</th>
            </tr>
          </thead>
          <tbody>
            {visibleCandidates.length === 0 ? (
              <tr>
                <td
                  colSpan={8}
                  style={{
                    textAlign: 'center',
                    color: '#8b949e',
                    fontSize: 11,
                    fontWeight: 700,
                    padding: '24px 0',
                  }}
                >
                  {loading ? 'Connecting to live feed...' : 'No candidates found'}
                </td>
              </tr>
            ) : (
              visibleCandidates.map((c) => (
                <tr key={c.instrumentId ?? `${c.symbol}-${c.strike}-${c.rank}`}>
                  <td className={rankClass(c.rank)}>{c.rank}</td>
                  <td>{c.symbol}{c.strike ? ` ${c.strike} ${c.assetType}` : ''}</td>
                  <td>{c.strategy || '--'}</td>
                  <td style={{ color: scoreColor(c.score) }}>{c.score != null ? c.score.toFixed(1) : '--'}</td>
                  <td>
                    <span className={styles['score-stars']}>{stars(c.score)}</span>{' '}
                    <span style={{ fontSize: 10, color: scoreColor(c.score) }}>{strengthLabel(c.score)}</span>
                  </td>
                  <td style={{ color: '#d29922' }}>{c.ltp || '--'}</td>
                  <td>{c.oi || '--'}</td>
                  <td className={trendClass(c.trend || '')}>{trendSymbol(c.trend || '')}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export default React.memo(LiveScannerLeaderboard);

