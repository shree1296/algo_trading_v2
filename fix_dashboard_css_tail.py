#!/usr/bin/env python3
"""
fix_dashboard_css_tail.py
Repairs the truncated Dashboard stylesheet by removing the incomplete final
declaration and appending the remaining Bloomberg-style CSS sections
(factor bars, overall score, context-mini, level list, drawer actions,
buttons, and responsive breakpoints).
"""
import sys

CSS_PATH = r"c:/Users/Romala/algo_trading_v2/frontend/src/Dashboard/styles/dashboard.css"

# The CSS tail that was missing (truncated mid-declaration at ".factor-bar")
CSS_TAIL = """
.dashboard-page-root .factor-bar { height: 5px; border-radius: 4px; background: #182130; overflow: hidden; }
.dashboard-page-root .factor-fill { display: block; height: 100%; border-radius: 4px; background: var(--dash-tone); }
.dashboard-page-root .factor-val { font-family: var(--dash-font-mono); color: var(--dash-secondary); font-size: 9.5px; }
.dashboard-page-root .overall-score { display: flex; align-items: center; justify-content: space-between; margin-top: 9px; padding-top: 9px; border-top: 1px solid var(--dash-border); font-size: 11px; color: var(--dash-secondary); }
.dashboard-page-root .overall-score b { font-family: var(--dash-font-mono); font-size: 22px; color: var(--dash-tone); }
.dashboard-page-root .overall-score small { font-size: 11px; color: var(--dash-muted); }

.dashboard-page-root .context-mini { display: flex; flex-direction: column; gap: 6px; }
.dashboard-page-root .context-mini > div { display: flex; justify-content: space-between; font-size: 10.5px; }
.dashboard-page-root .context-mini dt { color: var(--dash-secondary); }
.dashboard-page-root .context-mini dd { font-weight: 700; color: var(--dash-tone); font-size: 10px; }

.dashboard-page-root .level-list { list-style: none; display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }
.dashboard-page-root .level-item { display: flex; align-items: center; gap: 6px; font-size: 10.5px; }
.dashboard-page-root .level-dot { width: 7px; height: 7px; border-radius: 50%; background: var(--dash-tone); flex-shrink: 0; }
.dashboard-page-root .level-label { color: var(--dash-secondary); }
.dashboard-page-root .level-val { margin-left: auto; font-family: var(--dash-font-mono); font-weight: 600; color: var(--dash-text); }

.dashboard-page-root .drawer-actions { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; padding: 10px 12px; border-top: 1px solid var(--dash-border); }
.dashboard-page-root .btn { border: none; border-radius: 7px; padding: 9px 12px; font-size: 11px; font-weight: 700; letter-spacing: .5px; cursor: pointer; font-family: inherit; }
.dashboard-page-root .btn-ghost { background: var(--dash-card2); border: 1px solid var(--dash-border-strong); color: var(--dash-primary); }
.dashboard-page-root .btn-primary { background: linear-gradient(135deg, var(--dash-positive), #16a34a); color: #04140a; }

/* ============================================================ RESPONSIVE */
@media (max-width: 1600px) {
  .dashboard-page-root .kpi-value { font-size: 19px; }
  .dashboard-page-root .stat-value, .dashboard-page-root .summary-value { font-size: 18px; }
}
@media (max-width: 1440px) {
  .dashboard-page-root .hero-top { grid-template-columns: 270px 1fr 220px; }
  .dashboard-page-root .pool-main { grid-template-columns: 1fr 310px; }
}
@media (max-width: 1366px) {
  .dashboard-page-root .kpi-value { font-size: 17px; }
  .dashboard-page-root .stage-node { width: 40px; height: 40px; }
}
@media (max-width: 1200px) {
  .dashboard-page-root .kpi-row { grid-template-columns: repeat(4, 1fr); }
  .dashboard-page-root .stats-row { grid-template-columns: repeat(4, 1fr); }
  .dashboard-page-root .hero-top { grid-template-columns: 1fr; }
  .dashboard-page-root .hero-bottom { grid-template-columns: repeat(2, 1fr); }
  .dashboard-page-root .pool-summary { grid-template-columns: repeat(3, 1fr); }
  .dashboard-page-root .pool-main { grid-template-columns: 1fr; }
  .dashboard-page-root .details-drawer { position: static; }
}
@media (max-width: 768px) {
  .dashboard-page-root .kpi-row, .dashboard-page-root .stats-row { grid-template-columns: repeat(2, 1fr); }
  .dashboard-page-root .hero-bottom, .dashboard-page-root .pool-summary { grid-template-columns: 1fr; }
  .dashboard-page-root .pipeline { flex-wrap: wrap; gap: 10px; }
  .dashboard-page-root .pipeline-arrow { display: none; }
}
"""


def main() -> int:
    with open(CSS_PATH, "r", encoding="utf-8") as fh:
        content = fh.read()

    # Remove the incomplete trailing ".factor-bar" declaration (truncated mid-rule).
    marker = ".dashboard-page-root .factor-bar"
    idx = content.rfind(marker)
    if idx == -1:
        print("ERROR: could not locate truncated .factor-bar rule")
        return 1

    content = content[:idx]

    with open(CSS_PATH, "w", encoding="utf-8") as fh:
        fh.write(content + CSS_TAIL)

    print(f"OK: repaired {CSS_PATH}")
    print(f"New length: {len(content + CSS_TAIL)} chars")
    return 0


if __name__ == "__main__":
    sys.exit(main())
