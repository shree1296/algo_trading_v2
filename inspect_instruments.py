"""Inspect instruments.csv to determine dynamic sector classification sources."""

import os
import sys

import pandas as pd

CSV_PATH = r"c:\Users\Romala\algo_trading_v2\data\instruments.csv"


def main() -> None:
    if not os.path.exists(CSV_PATH):
        print(f"ERROR: {CSV_PATH} not found")
        return

    df = pd.read_csv(CSV_PATH)
    print(f"Total rows: {len(df)}")
    print(f"Columns: {df.columns.tolist()}")
    print()

    # Segments
    if "segment" in df.columns:
        print("Segments:", df["segment"].unique().tolist())
        print()

    # NSE equity symbols (segment == NSE, instrument_type == EQ)
    eq = df[(df["segment"] == "NSE") & (df["instrument_type"] == "EQ")]
    print(f"NSE EQ count: {len(eq)}")
    if not eq.empty:
        symbols = eq["tradingsymbol"].head(50).tolist()
        print(f"Sample NSE EQ symbols: {symbols}")
    print()

    # Indices
    idx = df[df["segment"] == "INDICES"]
    print(f"INDICES count: {len(idx)}")
    if not idx.empty:
        print(f"Index symbols: {idx['tradingsymbol'].tolist()}")
    print()

    # Check for any sector/industry/semantic columns
    for col in df.columns:
        if any(k in col.lower() for k in ("sector", "industry", "group", "class", "category")):
            print(f"FOUND semantic column: {col}")
            print(f"  Unique values: {df[col].unique()[:20].tolist()}")
    print()

    # Optionable underlyings (NFO-OPT underlying names)
    nfo_opt = df[df["segment"] == "NFO-OPT"]
    if not nfo_opt.empty and "name" in nfo_opt.columns:
        underlyings = nfo_opt["name"].unique().tolist()
        print(f"NFO-OPT underlying count: {len(underlyings)}")
        print(f"Underlyings: {underlyings[:80]}")


if __name__ == "__main__":
    main()

