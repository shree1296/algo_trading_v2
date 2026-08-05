#!/usr/bin/env python3
"""
fix_index_tokens_sensex_finnifty.py

Adds SENSEX and FINNIFTY to INDEX_TOKENS in market_state.py using the
REAL tokens confirmed from your own instruments.csv (not guessed):

    SENSEX   = 265     (BSE, INDICES, EQ, no expiry -- exact match)
    FINNIFTY = 257801  (NSE, INDICES, "NIFTY FIN SERVICE" -- exact match)

For comparison, the existing entries are:
    NIFTY     = 256265
    BANKNIFTY = 260105
    INDIA_VIX = 264969

This only touches INDEX_TOKENS in market_state.py. It does NOT touch:
  - websocket_compat.py (INDEX_SYMBOLS, snapshot handling)
  - market_status_service.py (_get_live_quotes REST handling)
  - dashboard_header_service.py (header response fields)
These need separate, small follow-up patches once this one is verified
to not break anything.

SAFE BY DESIGN: dry-run by default, .bak backup, skips if anchor not found.

Usage:
    python fix_index_tokens_sensex_finnifty.py [ROOT_DIR]            # dry run
    python fix_index_tokens_sensex_finnifty.py [ROOT_DIR] --apply    # write
"""

import sys
import re
import difflib
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else Path(".")
APPLY = "--apply" in sys.argv

REL_PATH = "backend_v2/layer1_market/market_state.py"


def main():
    path = ROOT / REL_PATH
    print(f"Root: {ROOT.resolve()}")
    print(f"Mode: {'APPLY (writing changes)' if APPLY else 'DRY RUN (no changes will be written)'}\n")

    if not path.exists():
        print(f"[SKIP] file not found at {path}")
        return

    text = path.read_text(encoding="utf-8")

    if "SENSEX" in text and "265" in text:
        print("[WARN] 'SENSEX' already appears somewhere in this file.")
        print("       Inspect manually before applying to avoid duplicate entries.")
        print("       Continuing anyway to show what WOULD be inserted...")

    match = re.search(r'^([ \t]*)264969\s*:\s*"INDIA_VIX"\s*,?\s*$', text, re.MULTILINE)
    if not match:
        print("[SKIP] Could not find the anchor line `264969: \"INDIA_VIX\"` in this file.")
        print("       File may differ from what was analyzed -- no changes made.")
        print("       Search this file manually for INDEX_TOKENS and paste back its exact")
        print("       definition so I can write a correctly-anchored patch.")
        return

    indent = match.group(1)
    anchor_line = match.group(0)
    if not anchor_line.rstrip().endswith(","):
        fixed_anchor = anchor_line.rstrip() + ","
    else:
        fixed_anchor = anchor_line

    new_lines = (
        f"{fixed_anchor}\n"
        f'{indent}265: "SENSEX",\n'
        f'{indent}257801: "FINNIFTY",'
    )

    new_text = text.replace(anchor_line, new_lines, 1)

    print(f"{'='*70}\nFix: add SENSEX (265) and FINNIFTY (257801) to INDEX_TOKENS\n{'='*70}")
    diff = difflib.unified_diff(
        text.splitlines(keepends=True),
        new_text.splitlines(keepends=True),
        fromfile=str(path) + " (before)",
        tofile=str(path) + " (after)",
    )
    sys.stdout.writelines(diff)
    print()

    if APPLY:
        backup = path.with_suffix(path.suffix + ".bak")
        if not backup.exists():
            backup.write_text(text, encoding="utf-8")
            print(f"[BACKUP] {backup}")
        path.write_text(new_text, encoding="utf-8")
        print(f"[APPLIED] {REL_PATH}")
        print("\nNOTE: This only adds the tokens to INDEX_TOKENS. You still need to:")
        print("  1. Add SENSEX/FINNIFTY handling in websocket_compat.py (INDEX_SYMBOLS,")
        print("     _resolve_snapshot_quote, snapshot payload sent to clients)")
        print("  2. Add them to market_status_service.py's _get_live_quotes()")
        print("  3. Add them to dashboard_header_service.py's response")
        print("  These need their own review -- ask for the source of each first.")
    else:
        print(f"[DRY RUN] {REL_PATH} not modified (re-run with --apply to write)")


if __name__ == "__main__":
    main()