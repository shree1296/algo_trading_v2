#!/usr/bin/env python3
"""
lookup_instrument_tokens.py

Finds the REAL Kite instrument tokens for SENSEX and FINNIFTY (and NIFTY/
BANKNIFTY for cross-reference) from your local instruments.csv -- the same
file your backend already loads at startup ("Loaded 118664 instruments
from data\\instruments.csv").

Never guess these tokens -- they can differ by contract type (index vs
futures vs options) and change over time. This reads them directly from
your authoritative local data.

Usage:
    python lookup_instrument_tokens.py [path_to_instruments.csv]

Default path: data/instruments.csv (relative to current directory)
"""

import sys
import csv
from pathlib import Path

CSV_PATH = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data/instruments.csv")

SEARCH_TERMS = ["NIFTY 50", "NIFTY BANK", "SENSEX", "NIFTY FIN SERVICE", "FINNIFTY", "BSE SENSEX"]


def main():
    if not CSV_PATH.exists():
        print(f"[ERROR] File not found: {CSV_PATH.resolve()}")
        print("Pass the correct path as an argument, e.g.:")
        print(r"  python lookup_instrument_tokens.py data\instruments.csv")
        sys.exit(1)

    print(f"Reading: {CSV_PATH.resolve()}\n")

    matches = []
    with CSV_PATH.open(encoding="utf-8", errors="ignore") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []
        print(f"Columns found: {fieldnames}\n")

        # Common Kite instruments.csv columns:
        # instrument_token, exchange_token, tradingsymbol, name, last_price,
        # expiry, strike, tick_size, lot_size, instrument_type, segment, exchange
        name_col = "name" if "name" in fieldnames else None
        symbol_col = "tradingsymbol" if "tradingsymbol" in fieldnames else None
        segment_col = "segment" if "segment" in fieldnames else None
        itype_col = "instrument_type" if "instrument_type" in fieldnames else None

        for row in reader:
            name_val = (row.get(name_col) or "").upper() if name_col else ""
            symbol_val = (row.get(symbol_col) or "").upper() if symbol_col else ""
            segment_val = (row.get(segment_col) or "").upper() if segment_col else ""

            for term in SEARCH_TERMS:
                if term in name_val or term in symbol_val:
                    matches.append(row)
                    break

    if not matches:
        print("No matches found. Your CSV columns may use different names.")
        print("Open the file manually and search for 'SENSEX' / 'FINNIFTY' to locate the right column.")
        return

    # Prioritize INDICES segment (the underlying index itself, not futures/options)
    print(f"{'='*90}")
    print("ALL MATCHES (look for segment=INDICES and instrument_type=EQ or empty -- that's the underlying index)")
    print(f"{'='*90}\n")

    for row in matches:
        token = row.get("instrument_token", "?")
        symbol = row.get("tradingsymbol", "?")
        name = row.get("name", "?")
        segment = row.get("segment", "?")
        exchange = row.get("exchange", "?")
        itype = row.get("instrument_type", "?")
        expiry = row.get("expiry", "")

        marker = ""
        if segment.upper() == "INDICES" and not expiry:
            marker = "  <-- LIKELY the underlying index token"

        print(f"token={token:<12} symbol={symbol:<20} name={name:<25} "
              f"exchange={exchange:<8} segment={segment:<10} type={itype:<6}{marker}")

    print(f"\n{'='*90}")
    print(f"Total matches: {len(matches)}")
    print("Use the row(s) marked 'LIKELY the underlying index token' for INDEX_TOKENS in market_state.py.")
    print("If nothing is marked, manually pick the row where expiry is empty and segment is INDICES.")
    print(f"{'='*90}")


if __name__ == "__main__":
    main()