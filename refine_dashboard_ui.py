#!/usr/bin/env python3
"""
refine_dashboard_ui.py
Refines the migrated Dashboard UI to match new-ui.md look & layout and restores
all animations. No backend changes, no new hardcoded values.

Changes:
  1. Add `.dashboard-inner` container rule (page wrapper currently has no CSS).
  2. Fix CSS corruption: `.overall-score b` / `.overall-score small` jammed on one line.
  3. Restore `spark-grow` keyframes + apply to `.spark-bar` (sparkline animation).
  4. Align padding/spacing with new-ui.md tokens where drifted.
  5. Verify CSS brace balance.
"""
import os
import re

CSS_PATH = r"c:/Users/Romala/algo_trading_v2/frontend/src/Dashboard/styles/dashboard.css"


def patch_css(content: str) -> str:
    # ---- 1. Add .dashboard-inner container rule after .dashboard-page rule ----
    inner_block = """
/* ============================================================ PAGE INNER CONTAINER */
.dashboard-page-root .dashboard-inner {
  display: flex;
  flex-direction: column;
  gap: 12px;
  max-width: 1920px;
  margin: 0 auto;
}
"""
    # Find the .dashboard-page rule block
    page_marker = ".dashboard-page-root .dashboard-page {"
    if ".dashboard-page-root .dashboard-inner {" not in content and page_marker in content:
        # Insert inner block right before the .dashboard-page rule for logical grouping,
        # or simpler: right after the closing brace of the .dashboard-page rule.
        # We'll insert right after the .dashboard-page rule's closing brace.
        start = content.index(page_marker)
        # Find the closing brace of this rule (assume single-line rule body)
        close = content.index("}", start) + 1
        content = content[:close] + "\n" + inner_block + content[close:]

    # ---- 2. Fix CSS corruption: split jammed .overall-score rules ----
    broken = (
        ".dashboard-page-root .overall-score b { font-family: var(--dash-font-mono); "
        "font-size: 22px; color: var(--dash-tone); }"
        ".dashboard-page-root .overall-score small { font-size: 11px; color: var(--dash-muted); }"
    )
    fixed = (
        ".dashboard-page-root .overall-score b { font-family: var(--dash-font-mono); "
        "font-size: 22px; color: var(--dash-tone); }\n"
        ".dashboard-page-root .overall-score small { font-size: 11px; color: var(--dash-muted); }"
    )
    if broken in content:
        content = content.replace(broken, fixed)

    # ---- 3. Restore spark-grow keyframes + apply to .spark-bar ----
    # Replace the static sparkline rule with animated version + keyframes.
    old_spark = (
        ".dashboard-page-root .sparkline .spark-bar { fill: var(--dash-tone); opacity: .85; }\n"
        ".dashboard-page-root .sparkline .spark-line { stroke: var(--dash-tone); }"
    )
    new_spark = (
        ".dashboard-page-root .sparkline .spark-bar { fill: var(--dash-tone); opacity: .85; "
        "animation: dashSparkGrow .5s ease both; transform-origin: bottom; }\n"
        "@keyframes dashSparkGrow { from { transform: scaleY(0); opacity: 0; } "
        "to { transform: scaleY(1); opacity: .85; } }\n"
        ".dashboard-page-root .sparkline .spark-line { stroke: var(--dash-tone); }"
    )
    if old_spark in content:
        content = content.replace(old_spark, new_spark)

    # ---- 4. Align padding/spacing with new-ui.md tokens (where drifted) ----
    # .dashboard-page-root page padding was 12px 16px 22px; new-ui uses 12px 16px 22px already.
    # Harden .hero padding to match new-ui (12px 14px) - already correct.
    # Ensure .pool padding matches new-ui (14px 16px) - already correct.
    # Ensure .kpi-card min-height matches new-ui (64px) - already correct.
    # Add smooth hover transitions to pool/summary cards (present in new-ui.md).
    # We'll add a couple of missing refinements that new-ui.md has but current CSS dropped:
    pool_hover = """
.dashboard-page-root .summary-card { transition: transform .16s ease, border-color .16s ease; }
.dashboard-page-root .summary-card:hover { transform: translateY(-2px); }
.dashboard-page-root .kpi-card:hover { box-shadow: 0 8px 22px rgba(0,0,0,.4); }
.dashboard-page-root .pipeline-stage .stage-node { box-shadow: 0 0 16px -6px var(--dash-tone-glow, rgba(34,197,94,.32)); transition: transform .16s ease; }
.dashboard-page-root .pipeline-stage:hover .stage-node { transform: translateY(-2px) scale(1.04); }
"""
    if ".dashboard-page-root .summary-card:hover" not in content:
        content = content + "\n" + pool_hover

    return content


def verify_braces(content: str) -> bool:
    opens = content.count("{")
    closes = content.count("}")
    return opens == closes


def main() -> int:
    with open(CSS_PATH, "r", encoding="utf-8") as fh:
        content = fh.read()

    patched = patch_css(content)

    if not verify_braces(patched):
        print("ERROR: brace mismatch after patch")
        print(f"  opens={patched.count('{')} closes={patched.count('}')}")
        return 1

    with open(CSS_PATH, "w", encoding="utf-8") as fh:
        fh.write(patched)

    print(f"OK: patched {CSS_PATH}")
    print(f"  length: {len(content)} -> {len(patched)}")
    print(f"  braces balanced: opens={patched.count('{')} closes={patched.count('}')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
